# -*- coding: utf-8 -*-
"""Bangs-strip masks on the real DemoAnimeHead scalp exported by ZBrush."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine")); sys.path.insert(0, HERE)
import hairgen as hg
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from render_preview import shade
from test_engine import save, masked_part

SCALP = "C:/ZHairGen/state/ZHair_007_scalp.obj"
tmp = os.path.join(HERE, "out", "tmp"); os.makedirs(tmp, exist_ok=True)
V, F = hg.read_obj(SCALP)
F = [tuple(f) for f in F]
# decimate the head for drawing
rng = np.random.default_rng(0)
Fd = [F[i] for i in rng.choice(len(F), 9000, replace=False)]

def render(path, parts, views, lim):
    fig = plt.figure(figsize=(5 * len(views), 5), dpi=100)
    for vi, (el, az) in enumerate(views):
        ax = fig.add_subplot(1, len(views), vi + 1, projection="3d")
        for Vp, Fp, base in parts:
            W = Vp[:, [0, 2, 1]]
            pc = Poly3DCollection([W[list(f)] for f in Fp], linewidths=0)
            c = shade(W, Fp)
            pc.set_facecolor([(base[0] * s, base[1] * s, base[2] * s) for s in c])
            ax.add_collection3d(pc)
        (x0, x1), (y0, y1), (z0, z1) = lim
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1); ax.set_box_aspect((1, 1, 1))
        ax.view_init(el, az); ax.set_axis_off()
    plt.tight_layout(); plt.savefig(path); plt.close(fig)

def run(tag, P, pred, views=((10, 90), (10, 40), (40, 90))):
    mV, mF = masked_part(V, F, pred)
    sc = os.path.join(tmp, "rs.obj"); mk = os.path.join(tmp, "rm.obj")
    save(sc, V, F); save(mk, mV, mF)
    out = os.path.join(tmp, tag + ".obj")
    print(tag, "mask faces", len(mF), hg.grow(sc, mk, P, out, os.path.join(tmp, tag + ".json")))
    HV, HF = hg.read_obj(out)
    render(os.path.join(HERE, "out", tag + ".png"), [(V, Fd, (0.9, 0.78, 0.7)), (HV, HF, (0.55, 0.42, 0.32))],
           views, ((-0.8, 0.8), (-0.8, 0.8), (-0.6, 1.0)))

leaf = {"fitw": 1, "clump": 0, "rootw": 15, "peak": 28, "tip": 0.61, "flat": 0.26,
        "g1n": 4, "g1d": 50, "g2n": 9, "g2d": 30, "grand": 40, "spread": 40, "length": 40}
face_z = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
strip = lambda p: 0.55 < p[1] < 0.8 and p[2] * face_z > 0.25 and abs(p[0]) < 0.3
run("real_one", dict(leaf, count=1), strip)
run("real_three", dict(leaf, count=3), lambda p: 0.55 < p[1] < 0.8 and p[2] * face_z > 0.2 and abs(p[0]) < 0.55)
