# -*- coding: utf-8 -*-
"""Offline regression tests for the ZHairGen engine (no ZBrush needed).
Run: python -I tests/test_engine.py"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import hairgen as hg  # noqa: E402


def uv_sphere(r=10.0, nu=64, nv=32, center=(0, 0, 0)):
    V = [(0, r, 0)]
    for i in range(1, nv):
        th = np.pi * i / nv
        for j in range(nu):
            ph = 2 * np.pi * j / nu
            V.append((r * np.sin(th) * np.cos(ph), r * np.cos(th), r * np.sin(th) * np.sin(ph)))
    V.append((0, -r, 0))
    V = np.asarray(V) + np.asarray(center)
    F = []
    for j in range(nu):
        F.append((0, 1 + (j + 1) % nu, 1 + j))
    for i in range(nv - 2):
        o0 = 1 + i * nu
        o1 = o0 + nu
        for j in range(nu):
            j1 = (j + 1) % nu
            F.append((o0 + j, o0 + j1, o1 + j1, o1 + j))
    last = len(V) - 1
    o = 1 + (nv - 2) * nu
    for j in range(nu):
        F.append((o + j, o + (j + 1) % nu, last))
    return V, F


def save(path, V, F):
    hg.write_obj(path, V, [("g", F)])


def masked_part(V, F, pred):
    keep = [f for f in F if all(pred(V[i]) for i in f)]
    used = sorted({i for f in keep for i in f})
    remap = {o: n for n, o in enumerate(used)}
    return V[used], [tuple(remap[i] for i in f) for f in keep]


def check_closed(V, groups):
    """every strand: each edge used by exactly 2 faces, consistent orientation, positive volume"""
    for name, faces in groups:
        edges = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                edges[(a, b)] = edges.get((a, b), 0) + 1
        for (a, b), c in edges.items():
            assert c == 1, (name, "duplicate directed edge")
            assert (b, a) in edges, (name, "open edge")
        vol = 0.0
        for f in faces:
            for k in range(1, len(f) - 1):
                vol += np.dot(V[f[0]], np.cross(V[f[k]], V[f[k + 1]])) / 6.0
        assert vol > 0, (name, "inside-out", vol)


def groups_of(path):
    V, _ = hg.read_obj(path)
    groups = []
    cur = None
    with open(path) as f:
        for line in f:
            if line.startswith("g "):
                cur = (line.split()[1], [])
                groups.append(cur)
            elif line.startswith("f "):
                cur[1].append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])
    return V, groups


def main():
    tmp = tempfile.mkdtemp(prefix="zhg_")
    try:
        V, F = uv_sphere()
        scalp = os.path.join(tmp, "scalp.obj")
        mask = os.path.join(tmp, "mask.obj")
        save(scalp, V, F)
        mV, mF = masked_part(V, F, lambda p: p[1] > 2.0)
        save(mask, mV, mF)
        st = os.path.join(tmp, "s.json")
        out = os.path.join(tmp, "h.obj")
        P = {"count": 80, "seed": 3}
        info = hg.grow(scalp, mask, P, out, st)
        print("grow", info)
        HV, groups = groups_of(out)
        assert len(groups) == 80
        check_closed(HV, groups)
        # strands stay outside the head (except the embedded roots)
        R, K, per = hg.strand_layout(hg.clean_params(P))
        tips = HV[per - 1::per]
        d = np.linalg.norm(tips, axis=1)
        assert (d > 10.0).all(), d.min()
        centers = np.stack([HV[i * per + 1:i * per + 1 + R * K].reshape(R, K, 3).mean(1) for i in range(80)])
        dc = np.linalg.norm(centers[:, 2:], axis=2)
        assert dc.min() > 9.9, dc.min()
        # identity update: unchanged mesh + same params -> same vertices
        out2 = os.path.join(tmp, "h2.obj")
        hg.update(out, P, out2, st)
        V2, _ = hg.read_obj(out2)
        err = np.abs(V2 - HV).max()
        print("identity update max err", err)
        assert err < 1e-3, err
        # edit: bend strand 0 (move its verts), update -> stays bent, keeps topology
        E = HV.copy()
        t = np.linspace(0, 1, per)
        E[:per] += np.outer(t ** 2, [3.0, 0, 0])
        edited = os.path.join(tmp, "e.obj")
        hg.write_obj(edited, E, [("g", [tuple(f) for f in groups[0][1]])])
        out3 = os.path.join(tmp, "h3.obj")
        hg.update(edited, P, out3, st)
        V3, _ = hg.read_obj(out3)
        assert np.abs(V3[per - 1] - E[per - 1]).max() < 1e-3  # tip follows the edit
        # profile change: width x2, flat 1, sides 8, segments 24
        P2 = dict(P, width=4.0, flat=1.0, sides=8, segments=24)
        out4 = os.path.join(tmp, "h4.obj")
        info4 = hg.update(out3, P2, out4, st)
        HV4, g4 = groups_of(out4)
        check_closed(HV4, g4)
        R4, K4, per4 = hg.strand_layout(hg.clean_params(P2))
        assert len(HV4) == per4 * 80
        print("profile update", info4)
        # update again with unchanged params is identity
        out5 = os.path.join(tmp, "h5.obj")
        hg.update(out4, P2, out5, st)
        assert np.abs(hg.read_obj(out5)[0] - HV4).max() < 1e-3
        # smooth
        hg.update(out4, P2, os.path.join(tmp, "h6.obj"), st, smooth=3)
        # card mode
        P3 = dict(P2, card=1)
        info7 = hg.update(out4, P3, os.path.join(tmp, "h7.obj"), st)
        print("card", info7)
        # regrow with new params
        info8 = hg.regrow(dict(P, count=300, curl=2, clump=80, seed=9), os.path.join(tmp, "h8.obj"), st)
        print("regrow", info8)
        HV8, g8 = groups_of(os.path.join(tmp, "h8.obj"))
        check_closed(HV8, g8)
        # topology mismatch is reported
        try:
            hg.update(out, P, os.path.join(tmp, "x.obj"), st)
            raise AssertionError("expected TOPO")
        except hg.HairError as e:
            assert e.code == "TOPO"
        # CLI round trip through job.txt / report.txt
        base = os.path.join(tmp, "base")
        os.makedirs(base)
        with open(os.path.join(base, "job.txt"), "w") as f:
            f.write("mode=grow\nscalp=%s\nmask=%s\ncount=50\nlength=30\n" % (scalp, mask))
        cli = os.path.join(HERE, "..", "engine", "hairgen_cli.py")
        subprocess.check_call([sys.executable, cli, base])
        rep = open(os.path.join(base, "report.txt")).read()
        print(rep.strip())
        assert rep.startswith("HG_OK ZHair_001")
        with open(os.path.join(base, "job.txt"), "w") as f:
            f.write("mode=update\nname=ZHair_001.\nhair=%s\nwidth=3\n" % os.path.join(base, "out", "ZHair_001.obj"))
        subprocess.check_call([sys.executable, cli, base])
        rep = open(os.path.join(base, "report.txt")).read()
        assert rep.startswith("HG_OK ZHair_001"), rep
        with open(os.path.join(base, "job.txt"), "w") as f:
            f.write("mode=update\nname=Body\nhair=x\n")
        subprocess.check_call([sys.executable, cli, base])
        rep = open(os.path.join(base, "report.txt")).read()
        assert rep.startswith("HG_ER NOTHAIR"), rep
        print("ALL TESTS PASSED")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
