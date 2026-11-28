# -*- coding: utf-8 -*-
"""
ZHairGen engine: grows editable hair strands from a masked scalp region and
rebuilds strand meshes after the user has edited them in ZBrush.

Mesh layout (the contract that makes "Update" possible):
  solid strand : [root cap centre] + R rings x K verts + [tip]   (closed, watertight)
  card  strand : R rings x 2 verts + [tip]                        (open strip)
Strands are written one after another, each as its own OBJ group (= ZBrush
polygroup). Update reads the edited OBJ back, recovers each strand's centre
line, twist (side vector) and per-ring scale from that layout, and builds the
strands again with the new profile settings.
"""
import json
import math
import os

import numpy as np
from scipy.spatial import cKDTree

VERSION = "1.1.0"

DEFAULTS = {
    "count": 120,      # number of strands
    "length": 40.0,    # % of the SubTool's largest bounding-box side
    "width": 2.0,      # strand width, % of that size
    "flat": 0.45,      # thickness / width (1 = round)
    "tip": 0.35,       # how much of the length tapers to the tip (0..1)
    "droop": 50.0,     # gravity 0..100
    "lift": 15.0,      # how much strands stand up from the scalp 0..100
    "spread": 40.0,    # 0..100 start direction: 0 = straight down, 100 = away from the mask centre
    "curl": 0.0,       # curl radius in strand widths 0..10
    "curlfreq": 2.0,   # curl turns along a strand
    "clump": 40.0,     # 0..100 tips pulled to their clump
    "clumpsize": 8,    # strands per clump
    "random": 25.0,    # 0..100 length / direction randomness
    "sides": 6,        # ring vertices (solid)
    "segments": 16,    # rings along a strand
    "seed": 1,
    "card": 0,         # 1 = open flat strips (game cards) instead of solids
    "gflip": 0,        # 1 = gravity +Y instead of -Y
    "smooth": 0,       # centre-line smoothing passes on update
    # --- 1.1
    "fan": 0.0,        # 0..100 tips fan out away from the middle of the hair mass
    "rootw": 100.0,    # 0..100 width at the root, % of the widest point
    "peak": 0.0,       # 0..100 where along the strand the widest point is (0 = at the root)
    "g1n": 0,          # coarse grooves per broad face
    "g1d": 0.0,        # 0..100 coarse groove depth
    "g2n": 0,          # fine grooves per broad face
    "g2d": 0.0,        # 0..100 fine groove depth
    "grand": 40.0,     # 0..100 groove randomness (wander, depth variation)
    "fitw": 0,         # 1 = each strand is as wide as its share of the mask
}


class HairError(Exception):
    """code is a short ASCII token that the ZScript side maps to a message."""

    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code = code
        self.detail = detail


# --------------------------------------------------------------------- OBJ io
def read_obj(path):
    """Return (V (n,3) float, faces list[list[int]] 0-based)."""
    if not os.path.isfile(path):
        raise HairError("NOFILE", path)
    vs = []
    faces = []
    with open(path, "r", encoding="latin-1") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                vs.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("f "):
                idx = []
                for tok in line.split()[1:]:
                    i = int(tok.split("/")[0])
                    idx.append(i - 1 if i > 0 else len(vs) + i)
                if len(idx) >= 3:
                    faces.append(idx)
    V = np.asarray(vs, dtype=np.float64).reshape(-1, 3)
    return V, faces


def triangulate(faces):
    tris = []
    for f in faces:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
    return np.asarray(tris, dtype=np.int64).reshape(-1, 3)


def write_obj(path, verts, groups, uvs=None):
    """groups: list of (name, faces list[tuple]) with 0-based indices."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="ascii", newline="\n") as f:
        f.write("# ZHairGen %s\n" % VERSION)
        f.write("".join("v %.6f %.6f %.6f\n" % tuple(v) for v in verts))
        if uvs is not None:
            f.write("".join("vt %.6f %.6f\n" % tuple(t) for t in uvs))
        for name, fl in groups:
            f.write("g %s\n" % name)
            if uvs is not None:
                f.write("".join("f " + " ".join("%d/%d" % (i + 1, i + 1) for i in fc) + "\n" for fc in fl))
            else:
                f.write("".join("f " + " ".join(str(i + 1) for i in fc) + "\n" for fc in fl))
    os.replace(tmp, path)


# ------------------------------------------------------------------ geometry
def _norm(a, axis=-1):
    n = np.linalg.norm(a, axis=axis, keepdims=True)
    return a / np.maximum(n, 1e-12)


def tri_data(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    cr = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    return a, b, c, _norm(cr), area


class Scalp:
    """Collision surface: dense surface samples with outward normals."""

    def __init__(self, V, faces, rng):
        T = triangulate(faces)
        if len(T) == 0:
            raise HairError("EMPTYSCALP")
        a, b, c, n, area = tri_data(V, T)
        cen = (a + b + c) / 3.0
        # orient outward: area-weighted normals should point away from the centroid
        mc = (cen * area[:, None]).sum(0) / max(area.sum(), 1e-12)
        if (np.einsum("ij,ij->i", n, cen - mc) * area).sum() < 0:
            n = -n
            self.flipped = True
        else:
            self.flipped = False
        self.size = float(np.max(V.max(0) - V.min(0)))
        if self.size <= 0:
            raise HairError("EMPTYSCALP")
        # extra area samples so coarse meshes still collide well
        target = int(min(400000, max(60000, len(T))))
        extra = max(0, target - len(T))
        pts = [cen]
        nrm = [n]
        if extra > 0 and area.sum() > 0:
            pick = rng.choice(len(T), size=extra, p=area / area.sum())
            u = rng.random((extra, 2))
            flip = u.sum(1) > 1
            u[flip] = 1 - u[flip]
            p = a[pick] + (b[pick] - a[pick]) * u[:, :1] + (c[pick] - a[pick]) * u[:, 1:]
            pts.append(p)
            nrm.append(n[pick])
        self.pts = np.vstack(pts)
        self.nrm = np.vstack(nrm)
        self.tree = cKDTree(self.pts)
        self.spacing = math.sqrt(max(area.sum(), 1e-12) / len(self.pts)) * 1.5

    def nearest(self, P):
        d, i = self.tree.query(P)
        return self.pts[i], self.nrm[i], d

    def push_out(self, P, clear):
        """Move points that are inside / closer than `clear` (per point) to the surface."""
        s, n, _ = self.nearest(P)
        rel = P - s
        sd = np.einsum("ij,ij->i", rel, n)
        lateral = np.linalg.norm(rel - sd[:, None] * n, axis=1)
        hit = (sd < clear) & (lateral < 3.0 * self.spacing + clear) & (sd > -0.25 * self.size)
        P = P.copy()
        P[hit] += n[hit] * (clear[hit] - sd[hit])[:, None]
        return P, hit, n


def sample_roots(mV, mfaces, count, rng):
    T = triangulate(mfaces)
    if len(T) == 0:
        raise HairError("NOMASK")
    a, b, c, n, area = tri_data(mV, T)
    if area.sum() <= 0:
        raise HairError("NOMASK")
    ncand = int(min(80000, max(4000, 25 * count)))
    pick = rng.choice(len(T), size=ncand, p=area / area.sum())
    u = rng.random((ncand, 2))
    flip = u.sum(1) > 1
    u[flip] = 1 - u[flip]
    cand = a[pick] + (b[pick] - a[pick]) * u[:, :1] + (c[pick] - a[pick]) * u[:, 1:]
    roots = farthest_points(cand, count, rng)
    # Lloyd relaxation: each root moves to the centre of the patch it owns, so a
    # single strand sits in the middle of the mask and many strands are even
    k = len(roots)
    ctree = cKDTree(cand)
    for _ in range(8):
        _, own = cKDTree(roots).query(cand)
        sums = np.zeros((k, 3))
        np.add.at(sums, own, cand)
        cnt = np.bincount(own, minlength=k).astype(np.float64)
        ok = cnt > 0
        cen = roots.copy()
        cen[ok] = sums[ok] / cnt[ok, None]
        _, snap = ctree.query(cen)  # stay on the surface
        roots = cand[snap]
    return roots, cand


def farthest_points(P, k, rng):
    k = int(max(1, min(k, len(P))))
    chosen = np.empty(k, dtype=np.int64)
    chosen[0] = rng.integers(len(P))
    d = np.linalg.norm(P - P[chosen[0]], axis=1)
    for i in range(1, k):
        j = int(np.argmax(d))
        chosen[i] = j
        d = np.minimum(d, np.linalg.norm(P - P[j], axis=1))
    return P[chosen]


# ---------------------------------------------------------------- polylines
def arc_param(C):
    seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    tot = s[-1]
    return (s / tot if tot > 0 else np.linspace(0, 1, len(C))), tot


def resample(C, t_new, extra=None, t_src=None):
    """Resample polyline C at fractions t_new (arc length unless t_src gives the
    parameter of each point of C); extra arrays follow along."""
    t = arc_param(C)[0] if t_src is None else np.asarray(t_src, dtype=np.float64)
    out = np.stack([np.interp(t_new, t, C[:, j]) for j in range(3)], axis=1)
    ex = []
    for E in extra or []:
        E = np.asarray(E, dtype=np.float64)
        if E.ndim == 1:
            ex.append(np.interp(t_new, t, E))
        else:
            ex.append(np.stack([np.interp(t_new, t, E[:, j]) for j in range(E.shape[1])], axis=1))
    return out, ex


def tangents(C):
    T = np.zeros_like(C)
    T[1:-1] = C[2:] - C[:-2]
    T[0] = C[1] - C[0]
    T[-1] = C[-1] - C[-2]
    return _norm(T)


def frames(C, side0=None, sides=None):
    """Side vectors per point: either given per point (orthogonalised) or parallel
    transported from side0."""
    T = tangents(C)
    S = np.zeros_like(C)
    if sides is not None:
        s = sides - np.einsum("ij,ij->i", sides, T)[:, None] * T
        bad = np.linalg.norm(s, axis=1) < 1e-6
        S = _norm(s)
        if bad.any():
            for i in np.nonzero(bad)[0]:
                S[i] = S[i - 1] if i > 0 else _any_perp(T[i])
    else:
        s = side0 - np.dot(side0, T[0]) * T[0]
        if np.linalg.norm(s) < 1e-6:
            s = _any_perp(T[0])
        S[0] = s / np.linalg.norm(s)
        for i in range(1, len(C)):
            s = S[i - 1] - np.dot(S[i - 1], T[i]) * T[i]
            if np.linalg.norm(s) < 1e-9:
                s = _any_perp(T[i])
            S[i] = s / np.linalg.norm(s)
    B = _norm(np.cross(T, S))
    return T, S, B


def _any_perp(t):
    a = np.array([1.0, 0, 0]) if abs(t[0]) < 0.9 else np.array([0, 1.0, 0])
    p = np.cross(t, a)
    return p / np.linalg.norm(p)


def taper(t, tip):
    tip = max(0.02, min(1.0, tip))
    p = 1.0 / tip
    return np.clip(1.0 - np.power(np.clip(t, 0, 1), p), 0.0, 1.0)


def profile(t, P):
    """Width along the strand (1 = full width): optional narrow root rising to the
    widest point at `peak`, then the tip taper."""
    prof = taper(t, P["tip"])
    rw = max(0.0, min(1.0, P["rootw"] / 100.0))
    pk = max(0.0, min(0.95, P["peak"] / 100.0))
    if rw < 1.0 and pk > 0.0:
        x = np.clip(np.asarray(t, dtype=np.float64) / pk, 0.0, 1.0)
        prof = prof * (rw + (1.0 - rw) * np.sin(0.5 * np.pi * x))
    return prof


def grooved(P):
    return (not P["card"]) and ((P["g1n"] > 0 and P["g1d"] > 0) or (P["g2n"] > 0 and P["g2d"] > 0))


def ring_sides(P):
    K = int(P["sides"])
    if not grooved(P):
        return K
    nf = max(P["g1n"] if P["g1d"] > 0 else 0, P["g2n"] if P["g2d"] > 0 else 0)
    K = max(K, int(math.ceil(nf * 12)) + 8, 16)
    K = min(K, 160)
    return K + (K % 2)  # even: vertices 0 and K/2 sit on the two edges


def ring_angles(K, P):
    """Angles of the ring vertices. Grooved rings are denser across the broad
    faces (uniform in x = cos(angle)) where the grooves are."""
    u = np.arange(K) / float(K)
    ang = 2.0 * np.pi * u
    if not grooved(P):
        return ang
    h = K // 2
    x = np.linspace(1.0, -1.0, h + 1)[:-1]  # top face, from the +S edge
    th = 0.5 * ang[:h] + 0.5 * np.arccos(x)
    return np.concatenate([th, th + np.pi])


def groove_depths(P, idx, t, ang):
    """Inward offset per ring vertex as a fraction of the strand's half thickness.
    t: (R,) ring fractions, ang: (K,) ring angles. Returns (R, K)."""
    R, K = len(t), len(ang)
    out = np.zeros((R, K))
    if not grooved(P):
        return out
    rng = np.random.default_rng([int(P["seed"]), int(idx), 977])
    gr = max(0.0, min(1.0, P["grand"] / 100.0))
    x = np.cos(ang)                      # position across the face, -1..1
    face = np.where(np.sin(ang) >= 0, 0, 1)
    fade = np.clip(np.asarray(t) / 0.12, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    for n, d, wf in ((int(P["g1n"]), P["g1d"], 0.30), (int(P["g2n"]), P["g2d"], 0.20)):
        if n <= 0 or d <= 0:
            continue
        depth = max(0.0, min(1.0, d / 100.0)) * 0.7
        span = 1.7 / n                    # grooves live in |x| < 0.85
        for fc in (0, 1):
            on = face == fc
            for j in range(n):
                x0 = -0.85 + span * (j + 0.5) + span * 0.35 * gr * (rng.random() - 0.5) * 2
                sig = span * wf * (1.0 + 0.6 * gr * (rng.random() - 0.5))
                f1, p1 = 0.5 + rng.random(), rng.random() * 2 * np.pi
                f2, p2 = 0.7 + 1.5 * rng.random(), rng.random() * 2 * np.pi
                xc = x0 + span * 0.45 * gr * np.sin(2 * np.pi * f1 * t + p1)        # wander
                xc = np.clip(xc, -0.85, 0.85)
                dj = depth * (1.0 + 0.5 * gr * (rng.random() - 0.5)) \
                    * (1.0 - 0.7 * gr * (0.5 + 0.5 * np.sin(2 * np.pi * f2 * t + p2))) * fade
                g = np.exp(-((x[None, :] - xc[:, None]) / sig) ** 2) * dj[:, None]
                out[:, on] += g[:, on]
    out[:, 0] = 0.0       # the two edge vertices stay put: Update finds the
    out[:, K // 2] = 0.0  # centre as their midpoint
    return np.minimum(out, 0.85)


def smooth_polyline(C, passes, keep=2):
    C = C.copy()
    for _ in range(int(passes)):
        C[keep:-1] = 0.5 * C[keep:-1] + 0.25 * (C[keep - 1:-2] + C[keep + 1:])
    return C


# ------------------------------------------------------------- strand mesh
def strand_layout(P):
    R = int(P["segments"])
    if P["card"]:
        return R, 2, R * 2 + 1
    K = ring_sides(P)
    return R, K, 1 + R * K + 1


def build_strand(C, root_n, P, unit, sides=None, scales=None, t_src=None, idx=0):
    """C: centre line from the (embedded) root to the tip.
    Returns verts (n,3), faces list, uvs (n,2) or None."""
    R, K, _ = strand_layout(P)
    r = 0.5 * P["width"] / 100.0 * unit
    t_ring = np.arange(R) / float(R)
    t_all = np.concatenate([t_ring, [1.0]])
    extra = []
    if sides is not None:
        extra.append(sides)
    if scales is not None:
        extra.append(scales)
    Cr, ex = resample(C, t_all, extra, t_src)
    sd = ex.pop(0) if sides is not None else None
    sc = ex.pop(0) if scales is not None else np.ones(len(t_all))
    # the width lies along the scalp, across the growth direction. The first
    # segment of C runs out of the embedded root (along the normal), so take the
    # direction further along and flatten it onto the scalp's tangent plane
    j = min(len(C) - 1, max(2, len(C) // 6))
    gdir = C[j] - C[0]
    gdir = gdir - np.dot(gdir, root_n) * root_n
    if np.linalg.norm(gdir) < 1e-9:
        gdir = tangents(Cr)[0]
    side0 = np.cross(gdir, root_n)
    if sd is not None:
        sd = sd[:R]
    T, S, B = frames(Cr[:R + 1], side0=side0, sides=None if sd is None else np.vstack([sd, sd[-1:]]))
    a = r * profile(t_ring, P) * sc[:R]
    a = np.maximum(a, r * 0.04)
    b = a * max(0.05, min(1.0, P["flat"]))
    verts = []
    faces = []
    uvs = None
    if P["card"]:
        for k in range(R):
            verts.append(Cr[k] - S[k] * a[k])
            verts.append(Cr[k] + S[k] * a[k])
        verts.append(Cr[R])
        for k in range(R - 1):
            i0 = 2 * k
            faces.append((i0, i0 + 1, i0 + 3, i0 + 2))
        i0 = 2 * (R - 1)
        faces.append((i0, i0 + 1, 2 * R))
        uvs = []
        for k in range(R):
            uvs.append((0.0, t_ring[k]))
            uvs.append((1.0, t_ring[k]))
        uvs.append((0.5, 1.0))
        return np.asarray(verts), faces, np.asarray(uvs)
    ang = ring_angles(K, P)
    ca, sa = np.cos(ang), np.sin(ang)
    dip = groove_depths(P, idx, t_ring, ang)
    verts.append(Cr[0])
    for k in range(R):
        px, py = ca * a[k], sa * b[k]
        if dip[k].any():  # push inwards along the ellipse normal
            nx, ny = ca * b[k], sa * a[k]
            nl = np.maximum(np.hypot(nx, ny), 1e-12)
            off = dip[k] * b[k]
            px = px - off * nx / nl
            py = py - off * ny / nl
        ring = Cr[k] + np.outer(px, S[k]) + np.outer(py, B[k])
        verts.extend(ring)
    verts.append(Cr[R])
    tip = 1 + R * K
    # root cap (faces away from the strand: -T)
    for j in range(K):
        faces.append((0, 1 + (j + 1) % K, 1 + j))
    for k in range(R - 1):
        o0 = 1 + k * K
        o1 = o0 + K
        for j in range(K):
            j1 = (j + 1) % K
            faces.append((o0 + j, o0 + j1, o1 + j1, o1 + j))
    o = 1 + (R - 1) * K
    for j in range(K):
        faces.append((o + j, o + (j + 1) % K, tip))
    return np.asarray(verts), faces, None


def recover_strand(Vs, P, unit):
    """Inverse of build_strand on (possibly edited) vertices of one strand.
    Returns centre line (R+1,3), side vectors (R+1,3), scales (R+1,)."""
    R, K, n = strand_layout(P)
    if P["card"]:
        rings = Vs[:2 * R].reshape(R, 2, 3)
        tip = Vs[2 * R]
        cen = rings.mean(1)
        side = rings[:, 1] - cen
    else:
        rings = Vs[1:1 + R * K].reshape(R, K, 3)
        tip = Vs[1 + R * K]
        if grooved(P):  # grooves are one-sided: use the two untouched edge vertices
            cen = 0.5 * (rings[:, 0] + rings[:, K // 2])
        else:
            cen = rings.mean(1)
        side = rings[:, 0] - cen
    C = np.vstack([cen, tip])
    meas = np.linalg.norm(side, axis=1)
    r = 0.5 * P["width"] / 100.0 * unit
    t_ring = np.arange(R) / float(R)
    pr = profile(t_ring, P)
    exp = np.maximum(r * pr, r * 0.04)
    sc = meas / exp
    # where the expected radius is tiny the ratio is noise: hold the nearest good value
    good = pr > 0.35
    if good.any():
        gi = np.nonzero(good)[0]
        near = gi[np.abs(np.arange(R)[:, None] - gi[None, :]).argmin(1)]
        sc = sc[near]
    sc = np.clip(sc, 0.01, 1000.0)  # mask-fitted strands can be far wider than Width
    sc = np.concatenate([sc, sc[-1:]])
    side = np.vstack([_norm(side), _norm(side)[-1:]])
    return C, side, sc


# -------------------------------------------------------------------- growth
def fit_widths(roots, cand, d0, rn, r):
    """Half width per strand so the strands together cover the mask: the extent of
    each root's share of the mask across its start direction."""
    side = _norm(np.cross(d0, rn))
    _, own = cKDTree(roots).query(cand)
    half = np.full(len(roots), r)
    for i in range(len(roots)):
        q = cand[own == i]
        if len(q) < 8:
            continue
        x = (q - roots[i]) @ side[i]
        lo, hi = np.percentile(x, [3, 97])
        half[i] = max(0.5 * (hi - lo) * 0.95, 1e-6)
    return half


def grow_centerlines(scalp, roots, P, rng, steps=40, cand=None):
    unit = scalp.size
    n = len(roots)
    r = 0.5 * P["width"] / 100.0 * unit
    L = P["length"] / 100.0 * unit
    rand = P["random"] / 100.0
    g = np.array([0.0, 1.0 if P["gflip"] else -1.0, 0.0])
    _, rn, _ = scalp.nearest(roots)
    lift = P["lift"] / 100.0
    Li = L * np.clip(1.0 + rand * 0.8 * (rng.random(n) - 0.5) * 2.0, 0.2, 2.0)
    h = Li / steps
    gt = g[None, :] - np.einsum("ij,j->i", rn, g)[:, None] * rn
    weak = np.linalg.norm(gt, axis=1) < 0.2
    if weak.any():  # crown: gravity is along the normal, pick a random tangent
        rv = rng.normal(size=(int(weak.sum()), 3))
        rv -= np.einsum("ij,ij->i", rv, rn[weak])[:, None] * rn[weak]
        gt[weak] = rv
    gt = _norm(gt)
    # spread: start away from the centre of the masked area (a parting / crown)
    sp = P["spread"] / 100.0
    if sp > 0 and n > 1:
        rt = roots - roots.mean(0)
        rt -= np.einsum("ij,ij->i", rt, rn)[:, None] * rn
        ok = np.linalg.norm(rt, axis=1) > 1e-9
        rt[~ok] = gt[~ok]
        gt = _norm(gt * (1.0 - sp) + _norm(rt) * sp)
    d = _norm(rn * lift + gt * (1.0 - lift) + rng.normal(size=(n, 3)) * 0.25 * rand)
    droop = P["droop"] / 100.0
    if P["fitw"] and cand is not None:
        rr = fit_widths(roots, cand, d, rn, r)
    else:
        rr = np.full(n, r)
    thick = rr * max(0.3, P["flat"])
    paths = np.zeros((n, steps + 1, 3))
    p = roots.copy()
    paths[:, 0] = p
    wander = rng.normal(size=(n, 3)) * rand * 0.08
    hug = 0.6 * (1.0 - lift)
    hug_dist = np.maximum(6.0 * thick, 0.04 * unit)
    for k in range(1, steps + 1):
        wander = 0.85 * wander + rng.normal(size=(n, 3)) * rand * 0.05
        d = _norm(d + g[None, :] * droop * 4.0 / steps + wander)
        p = p + d * h[:, None]
        ramp = np.minimum(1.0, k * h / np.maximum(3.0 * thick, 1e-9))
        clear = thick * (0.2 + 0.9 * ramp)
        p, hit, sn = scalp.push_out(p, clear)
        # hug the scalp: near the surface, bleed off the component that leaves it
        sp, sn2, _ = scalp.nearest(p)
        sd = np.einsum("ij,ij->i", p - sp, sn2)
        near = sd < hug_dist
        if near.any():
            dn = np.einsum("ij,ij->i", d[near], sn2[near])
            pull = np.maximum(dn, 0.0) * hug * (1.0 - sd[near] / hug_dist[near])
            d[near] = _norm(d[near] - pull[:, None] * sn2[near])
        if hit.any():
            dn = np.einsum("ij,ij->i", d[hit], sn[hit])
            d[hit] = _norm(d[hit] - np.minimum(dn, 0.0)[:, None] * sn[hit])
        paths[:, k] = p
    return paths, rn, rr / r


def apply_clumps(paths, roots, P, rng):
    n = len(roots)
    cs = max(1, int(P["clumpsize"]))
    nc = max(1, int(round(n / cs)))
    gidx_pts = farthest_points(roots, nc, rng)
    tree = cKDTree(roots)
    _, gidx = tree.query(gidx_pts)
    _, assign = cKDTree(roots[gidx]).query(roots)
    guide = gidx[assign]
    w = P["clump"] / 100.0
    steps = paths.shape[1] - 1
    t = np.linspace(0, 1, steps + 1)
    wt = w * np.power(t, 0.8)
    out = paths.copy()
    G = paths[guide]
    off = (roots - roots[guide])[:, None, :] * (1.0 - t)[None, :, None]
    target = G + off
    out = paths + (target - paths) * wt[None, :, None]
    return out, guide


def apply_fan(paths, P):
    """Spread the tips away from the middle of the hair mass (0 = off)."""
    f = P["fan"] / 100.0
    n = len(paths)
    if f <= 0 or n < 3:
        return paths
    m = paths.shape[1]
    t = np.linspace(0, 1, m)
    # neighbours by root: the local mean path is on the same side of the head,
    # so pushing away from it spreads strands sideways instead of off the scalp
    k = int(min(n, 8))
    _, nb = cKDTree(paths[:, 0]).query(paths[:, 0], k=k)
    M = paths[nb].mean(1)
    rel = paths - M
    grow = rel - rel[:, :1] * (1.0 - t)[None, :, None]  # only the divergence grows
    off = grow * (2.5 * f * np.power(t, 1.2))[None, :, None]
    # strands at the edge of the mask have one-sided neighbours: cap the push
    L = np.linalg.norm(np.diff(paths, axis=1), axis=2).sum(1)
    cap = (0.5 * f * L)[:, None] * t[None, :]
    ln = np.linalg.norm(off, axis=2)
    off *= np.minimum(1.0, cap / np.maximum(ln, 1e-12))[:, :, None]
    return paths + off


def apply_curl(paths, P, rng, guide, unit):
    amt = P["curl"]
    if amt <= 0:
        return paths
    r = 0.5 * P["width"] / 100.0 * unit
    A = amt * 2.0 * r
    n, m, _ = paths.shape
    t = np.linspace(0, 1, m)
    ramp = np.clip(t / 0.15, 0, 1)
    phase_c = rng.random(n) * 2 * np.pi
    phase = phase_c[guide] + rng.normal(size=n) * 0.3 * P["random"] / 100.0
    out = paths.copy()
    for i in range(n):
        C = paths[i]
        T, S, B = frames(C, side0=_any_perp(tangents(C)[0]))
        th = 2 * np.pi * P["curlfreq"] * t + phase[i]
        out[i] = C + (A * ramp)[:, None] * (np.cos(th)[:, None] * S + np.sin(th)[:, None] * B)
    return out


# ------------------------------------------------------------------ jobs
def clean_params(P):
    Q = dict(DEFAULTS)
    for k, v in (P or {}).items():
        if k in Q:
            try:
                Q[k] = type(DEFAULTS[k])(float(v))
            except (TypeError, ValueError):
                pass
    Q["count"] = int(min(5000, max(1, Q["count"])))
    Q["sides"] = int(min(16, max(3, Q["sides"])))
    Q["segments"] = int(min(128, max(3, Q["segments"])))
    Q["clumpsize"] = int(min(500, max(1, Q["clumpsize"])))
    Q["length"] = max(0.1, Q["length"])
    Q["width"] = max(0.01, Q["width"])
    Q["flat"] = min(1.0, max(0.05, Q["flat"]))
    Q["tip"] = min(1.0, max(0.02, Q["tip"]))
    Q["card"] = 1 if Q["card"] else 0
    Q["gflip"] = 1 if Q["gflip"] else 0
    Q["fitw"] = 1 if Q["fitw"] else 0
    for k in ("fan", "rootw", "peak", "g1d", "g2d", "grand"):
        Q[k] = min(100.0, max(0.0, Q[k]))
    Q["g1n"] = int(min(12, max(0, Q["g1n"])))
    Q["g2n"] = int(min(30, max(0, Q["g2n"])))
    if grooved(Q):  # wandering grooves look stair-stepped on few rings
        Q["segments"] = max(Q["segments"], 48)
    return Q


def build_all(centerlines, root_normals, P, unit, sides=None, scales=None, t_src=None):
    verts = []
    groups = []
    uvs = [] if P["card"] else None
    off = 0
    for i, C in enumerate(centerlines):
        v, f, uv = build_strand(C, root_normals[i], P, unit,
                                None if sides is None else sides[i],
                                None if scales is None else scales[i],
                                None if t_src is None else t_src[i], idx=i)
        verts.append(v)
        groups.append(("ZH%04d" % (i + 1), [tuple(x + off for x in fc) for fc in f]))
        if uvs is not None:
            uvs.append(uv)
        off += len(v)
    V = np.vstack(verts)
    return V, groups, (np.vstack(uvs) if uvs is not None else None)


def grow(scalp_obj, mask_obj, P, out_obj, state_path):
    P = clean_params(P)
    if P["curl"] > 0:  # a curl turn needs ~8 rings to look round
        P["segments"] = int(min(128, max(P["segments"], math.ceil(P["curlfreq"] * 8) + 2)))
    rng = np.random.default_rng(int(P["seed"]))
    sV, sF = read_obj(scalp_obj)
    mV, mF = read_obj(mask_obj)
    if len(mF) == 0:
        raise HairError("NOMASK")
    scalp = Scalp(sV, sF, np.random.default_rng(12345))
    roots, cand = sample_roots(mV, mF, P["count"], rng)
    steps = int(max(40, math.ceil(P["curlfreq"] * 12))) if P["curl"] > 0 else 40
    steps = max(steps, int(P["segments"]) + 8)
    paths, rn, wsc = grow_centerlines(scalp, roots, P, rng, steps=steps, cand=cand)
    paths, guide = apply_clumps(paths, roots, P, rng)
    paths = apply_fan(paths, P)
    paths = apply_curl(paths, P, rng, guide, scalp.size)
    # final collision pass (roots stay put)
    r = 0.5 * P["width"] / 100.0 * scalp.size
    thick = r * wsc * max(0.3, P["flat"])
    n, m, _ = paths.shape
    flat = paths[:, 2:].reshape(-1, 3)
    flat, _, _ = scalp.push_out(flat, np.repeat(thick, m - 2))
    paths[:, 2:] = flat.reshape(n, m - 2, 3)
    if P["smooth"] > 0:
        paths = np.stack([smooth_polyline(c, P["smooth"]) for c in paths])
    embed = thick * 0.8
    cls = [np.vstack([roots[i] - rn[i] * embed[i], paths[i]]) for i in range(n)]
    scl = None if not P["fitw"] else [np.full(len(c), wsc[i]) for i, c in enumerate(cls)]
    V, groups, uvs = build_all(cls, rn, P, scalp.size, scales=scl)
    write_obj(out_obj, V, groups, uvs)
    state = {
        "version": VERSION, "unit": scalp.size, "params": P, "nverts": int(len(V)),
        "nstrands": int(n), "root_normals": rn.round(6).tolist(),
        "scalp_obj": scalp_obj, "mask_obj": mask_obj,
    }
    save_state(state_path, state)
    return {"strands": n, "verts": int(len(V)), "faces": int(sum(len(g[1]) for g in groups))}


def update(hair_obj, P_new, out_obj, state_path, smooth=0):
    state = load_state(state_path)
    P_old = clean_params(state["params"])
    P = clean_params(P_new)
    # roots, growth and clump settings belong to the existing strands
    for k in ("count", "seed", "gflip"):
        P[k] = P_old[k]
    V, _ = read_obj(hair_obj)
    if len(V) != state["nverts"]:
        raise HairError("TOPO", "%d vs %d" % (len(V), state["nverts"]))
    unit = state["unit"]
    _, _, per = strand_layout(P_old)
    rn = np.asarray(state["root_normals"])
    cls, sides, scales = [], [], []
    for i in range(state["nstrands"]):
        C, S, sc = recover_strand(V[i * per:(i + 1) * per], P_old, unit)
        if smooth > 0:
            C = smooth_polyline(C, smooth, keep=1)
            S = _norm(smooth_polyline(S, smooth, keep=1))
            sc = smooth_polyline(sc[:, None].repeat(3, 1), smooth, keep=1)[:, 0]
        # width change scales the recovered per-ring scale relative to the old width
        cls.append(C)
        sides.append(S)
        scales.append(sc)
    if P["card"] != P_old["card"]:
        sides = None  # orientation convention differs between card and solid
    # recovered points sit at ring fractions k/R of the old strand: keep that
    # parameterisation so an unchanged strand is rebuilt exactly
    R_old = strand_layout(P_old)[0]
    tsrc = [np.arange(R_old + 1) / float(R_old)] * len(cls)
    Vn, groups, uvs = build_all(cls, rn, P, unit, sides, scales, tsrc)
    write_obj(out_obj, Vn, groups, uvs)
    state["params"] = P
    state["nverts"] = int(len(Vn))
    save_state(state_path, state)
    return {"strands": state["nstrands"], "verts": int(len(Vn)),
            "faces": int(sum(len(g[1]) for g in groups))}


def regrow(P_new, out_obj, state_path):
    state = load_state(state_path)
    return grow(state["scalp_obj"], state["mask_obj"], P_new, out_obj, state_path)


PARAM_ORDER = ["count", "length", "width", "flat", "tip", "droop", "lift", "clump",
               "clumpsize", "curl", "curlfreq", "random", "sides", "segments", "seed",
               "card", "gflip", "spread", "fan", "rootw", "peak", "g1n", "g1d", "g2n",
               "g2d", "grand", "fitw"]
PARAM_LINE = 13  # 12 chars + LF: ZScript reads line i at offset i*13


def write_params_txt(path, P):
    with open(path, "wb") as f:
        for k in PARAM_ORDER:
            f.write(("%12.4f" % float(P[k])).encode("ascii") + b"\n")


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)
    write_params_txt(path[:-5] + "_params.txt" if path.endswith(".json") else path + "_params.txt",
                     state["params"])


def load_state(path):
    if not os.path.isfile(path):
        raise HairError("NOSTATE", path)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
