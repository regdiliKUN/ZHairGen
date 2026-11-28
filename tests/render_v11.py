# -*- coding: utf-8 -*-
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import hairgen as hg
from render_preview import run, render
from test_engine import uv_sphere, save, masked_part
tmp = os.path.join(HERE, "out", "tmp"); os.makedirs(tmp, exist_ok=True)

def run_mask(tag, P, pred, views=((10, -90), (10, -20), (60, -60))):
    V, F = uv_sphere(nu=64, nv=32)
    sc = os.path.join(tmp, "s.obj"); mk = os.path.join(tmp, "m.obj")
    save(sc, V, F)
    mV, mF = masked_part(V, F, pred)
    save(mk, mV, mF)
    out = os.path.join(tmp, tag + ".obj")
    print(tag, hg.grow(sc, mk, P, out, os.path.join(tmp, tag + ".json")))
    HV, HF = hg.read_obj(out)
    render(os.path.join(HERE, "out", tag + ".png"), [(V, F, (0.9, 0.75, 0.65)), (HV, HF, (0.35, 0.25, 0.2))], views)

# bangs strip on the front-top
bangs = lambda p: p[1] > 4.0 and p[2] < -3.0
run_mask("v11_leaf3", {"count": 3, "fitw": 1, "clump": 0, "rootw": 25, "peak": 35, "tip": 0.6, "flat": 0.3,
                       "g1n": 3, "g1d": 60, "g2n": 8, "g2d": 35, "grand": 50, "length": 45, "segments": 32,
                       "spread": 20}, bangs)
run_mask("v11_fan0", {"count": 120, "clump": 0}, lambda p: p[1] > -1.0 and p[2] < 6.0)
run_mask("v11_fan60", {"count": 120, "clump": 0, "fan": 60}, lambda p: p[1] > -1.0 and p[2] < 6.0)
print("ok")
