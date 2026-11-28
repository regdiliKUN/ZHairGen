# -*- coding: utf-8 -*-
"""Render a real ZBrush scalp export + hair result: python tests/render_real.py NAME"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import hairgen as hg

def tris(F):
    return [f for f in F]

def render(name, out):
    sV, sF = hg.read_obj("C:/ZHairGen/state/%s_scalp.obj" % name)
    hV, hF = hg.read_obj("C:/ZHairGen/out/%s.obj" % name)
    step = max(1, len(sF) // 15000)
    sF = sF[::step]
    light = np.array([0.3, 0.5, 0.8]); light /= np.linalg.norm(light)
    fig = plt.figure(figsize=(16, 6), dpi=90)
    for vi, (el, az) in enumerate([(5, -90), (5, 0), (5, 90), (40, -60)]):
        ax = fig.add_subplot(1, 4, vi + 1, projection="3d")
        for V, F, base in ((sV, sF, (0.92, 0.8, 0.7)), (hV, hF, (0.35, 0.27, 0.22))):
            W = V[:, [0, 2, 1]]
            polys = [W[list(f)] for f in F]
            cols = []
            for p in polys:
                n = np.cross(p[1] - p[0], p[2] - p[0]); n /= (np.linalg.norm(n) + 1e-12)
                s = 0.3 + 0.7 * abs(float(n @ light))
                cols.append((base[0] * s, base[1] * s, base[2] * s))
            pc = Poly3DCollection(polys, linewidths=0); pc.set_facecolor(cols)
            ax.add_collection3d(pc)
        ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_zlim(-1.4, 1.1)
        ax.set_box_aspect((2.2, 2.2, 2.5)); ax.view_init(el, az); ax.set_axis_off()
    plt.tight_layout(); plt.savefig(out); plt.close(fig)

if __name__ == "__main__":
    n = sys.argv[1] if len(sys.argv) > 1 else "ZHair_003"
    render(n, os.path.join(HERE, "out", n + "_real.png")); print("ok")
