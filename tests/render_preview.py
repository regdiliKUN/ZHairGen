# -*- coding: utf-8 -*-
"""Render engine output on a synthetic head to PNG for a quick look (matplotlib)."""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, HERE)
import hairgen as hg
from test_engine import uv_sphere, save, masked_part

def shade(V, F, light=np.array([0.4, 0.6, 0.7])):
    light = light / np.linalg.norm(light)
    cols = []
    for f in F:
        n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        n /= (np.linalg.norm(n) + 1e-12)
        cols.append(0.25 + 0.75 * max(0.0, float(n @ light)))
    return np.array(cols)

def render(path, parts, views=((15, -90), (15, 0), (60, -60))):
    fig = plt.figure(figsize=(15, 5), dpi=90)
    for vi, (el, az) in enumerate(views):
        ax = fig.add_subplot(1, len(views), vi + 1, projection="3d")
        for V, F, base in parts:
            # matplotlib: swap Y/Z so Y is up
            W = V[:, [0, 2, 1]]
            polys = [W[list(f)] for f in F]
            c = shade(W, F)
            pc = Poly3DCollection(polys, linewidths=0)
            pc.set_facecolor([(base[0] * s, base[1] * s, base[2] * s) for s in c])
            ax.add_collection3d(pc)
        ax.set_xlim(-16, 16); ax.set_ylim(-16, 16); ax.set_zlim(-20, 12); ax.set_box_aspect((32, 32, 32))
        ax.view_init(el, az); ax.set_axis_off()
    plt.tight_layout(); plt.savefig(path); plt.close(fig)

def run(tag, P, tmp):
    V, F = uv_sphere(nu=48, nv=24)
    sc = os.path.join(tmp, "s.obj"); mk = os.path.join(tmp, "m.obj")
    save(sc, V, F)
    mV, mF = masked_part(V, F, lambda p: p[1] > -1.0 and p[2] < 6.0)
    save(mk, mV, mF)
    out = os.path.join(tmp, tag + ".obj")
    hg.grow(sc, mk, P, out, os.path.join(tmp, tag + ".json"))
    HV, HF = hg.read_obj(out)
    render(os.path.join(HERE, "out", tag + ".png"), [(V, F, (0.9, 0.75, 0.65)), (HV, HF, (0.35, 0.25, 0.2))])

if __name__ == "__main__":
    tmp = os.path.join(HERE, "out", "tmp"); os.makedirs(tmp, exist_ok=True)
    run("default", {}, tmp)
    run("chunky", {"count": 60, "width": 6, "clump": 70, "clumpsize": 5, "flat": 0.4}, tmp)
    run("curly", {"count": 150, "curl": 3, "curlfreq": 3, "length": 60}, tmp)
    print("ok")
