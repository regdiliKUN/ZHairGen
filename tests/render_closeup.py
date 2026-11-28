import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine")); sys.path.insert(0, HERE)
import hairgen as hg
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from render_preview import shade
tmp = os.path.join(HERE, "out", "tmp")
V, F = hg.read_obj(os.path.join(tmp, "v11_leaf3.obj"))
R, K, per = hg.strand_layout(hg.clean_params({"g1n": 3, "g1d": 60, "g2n": 8, "g2d": 35, "segments": 32}))
fig = plt.figure(figsize=(15, 6), dpi=100)
for si in range(3):
    lo = si * per
    sub = V[lo:lo + per]
    Fs = [tuple(i - lo for i in f) for f in F if lo <= f[0] < lo + per]
    W = sub[:, [0, 2, 1]]
    ax = fig.add_subplot(1, 3, si + 1, projection="3d")
    pc = Poly3DCollection([W[list(f)] for f in Fs], linewidths=0)
    c = shade(W, Fs)
    pc.set_facecolor([(0.75 * s, 0.6 * s, 0.45 * s) for s in c])
    ax.add_collection3d(pc)
    mn, mx = W.min(0), W.max(0); cen = (mn + mx) / 2; h = (mx - mn).max() / 2
    ax.set_xlim(cen[0] - h, cen[0] + h); ax.set_ylim(cen[1] - h, cen[1] + h); ax.set_zlim(cen[2] - h, cen[2] + h)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(5, -80); ax.set_axis_off()
plt.tight_layout(); plt.savefig(os.path.join(HERE, "out", "v11_closeup.png"))
