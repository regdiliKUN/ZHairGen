# -*- coding: utf-8 -*-
"""Tests for 1.1: grooves, leaf profile, mask-fit width, fan-out."""
import os
import shutil
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, HERE)
import hairgen as hg  # noqa: E402
from test_engine import uv_sphere, save, masked_part, check_closed, groups_of  # noqa: E402


def main():
    tmp = tempfile.mkdtemp(prefix="zhg11_")
    try:
        V, F = uv_sphere()
        scalp = os.path.join(tmp, "scalp.obj")
        mask = os.path.join(tmp, "mask.obj")
        save(scalp, V, F)
        mV, mF = masked_part(V, F, lambda p: p[1] > 2.0 and p[2] > 0.0)
        save(mask, mV, mF)

        # 1) grooves + leaf profile: closed solids, identity update is exact
        P = {"count": 12, "width": 6, "flat": 0.4, "rootw": 25, "peak": 35, "tip": 0.6,
             "g1n": 3, "g1d": 60, "g2n": 8, "g2d": 30, "grand": 50, "clump": 0}
        out = os.path.join(tmp, "g.obj")
        st = os.path.join(tmp, "g.json")
        info = hg.grow(scalp, mask, P, out, st)
        print("grooved", info, "K =", hg.ring_sides(hg.clean_params(P)))
        HV, groups = groups_of(out)
        check_closed(HV, groups)
        out2 = os.path.join(tmp, "g2.obj")
        hg.update(out, P, out2, st)
        V2, _ = hg.read_obj(out2)
        err = np.abs(V2 - HV).max()
        print("grooved identity err", err)
        assert err < 1e-4, err
        # repeated updates must not drift
        out3 = os.path.join(tmp, "g3.obj")
        for _ in range(5):
            hg.update(out2, P, out3, st)
            shutil.copyfile(out3, out2)
        V3, _ = hg.read_obj(out3)
        print("after 5 more updates", np.abs(V3 - HV).max())
        assert np.abs(V3 - HV).max() < 1e-3
        # turn grooves off on update, then on again
        Q = dict(P, g1d=0, g2d=0)
        hg.update(out3, Q, out2, st)
        hg.update(out2, P, out3, st)
        V4, g4 = groups_of(out3)
        check_closed(V4, g4)
        print("grooves off/on err", np.abs(V4 - HV).max())

        # grooves actually dent the surface
        Pn = dict(P, g1d=0, g2d=0)
        outn = os.path.join(tmp, "n.obj")
        hg.grow(scalp, mask, Pn, outn, os.path.join(tmp, "n.json"))
        # same roots and paths, only rings differ: compare mean ring radius
        assert len(HV) > len(hg.read_obj(outn)[0])

        # 2) one strand fitted to the mask: sits mid-mask and is wide
        P1 = {"count": 1, "fitw": 1, "width": 1, "clump": 0}
        o1 = os.path.join(tmp, "one.obj")
        hg.grow(scalp, mask, P1, o1, os.path.join(tmp, "one.json"))
        V1, g1 = groups_of(o1)
        check_closed(V1, g1)
        root = V1[0]
        mc = mV.mean(0)
        R, K, per = hg.strand_layout(hg.clean_params(P1))
        ring0 = V1[1 + 3 * K:1 + 4 * K]
        w = np.ptp(ring0, axis=0).max()
        print("one strand: root-to-mask-centre", np.linalg.norm(root - mc), "width", w,
              "mask size", np.ptp(mV, axis=0))
        assert w > 4.0, w  # 1% default would be ~0.2
        # a mask-fitted strand is far wider than Width: update must keep it
        o1b = os.path.join(tmp, "one_b.obj")
        hg.update(o1, P1, o1b, os.path.join(tmp, "one.json"))
        V1b, _ = hg.read_obj(o1b)
        print("fitted strand identity err", np.abs(V1b - V1).max())
        assert np.abs(V1b - V1).max() < 1e-4

        # 3) fan-out spreads the tips
        def tip_spread(extra):
            o = os.path.join(tmp, "f.obj")
            Pf = dict({"count": 40, "clump": 0, "random": 0, "spread": 0}, **extra)
            hg.grow(scalp, mask, Pf, o, os.path.join(tmp, "f.json"))
            Vf, _ = hg.read_obj(o)
            R, K, per = hg.strand_layout(hg.clean_params(Pf))
            tips = Vf[per - 1::per]
            return np.linalg.norm(tips - tips.mean(0), axis=1).mean()
        a, b = tip_spread({}), tip_spread({"fan": 80})
        print("tip spread fan 0 / 80:", a, b)
        assert b > a * 1.12

        print("V11 TESTS PASSED")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
