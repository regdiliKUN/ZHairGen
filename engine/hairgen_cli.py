# -*- coding: utf-8 -*-
"""
ZHairGen worker. ZBrush writes <base>/job.txt (key=value lines) and runs this
program; it answers in <base>/report.txt, first line:
    HG_OK ZHair_NNN        success, mesh in <base>/out/ZHair_NNN.obj
    HG_ER CODE             failure (CODE is mapped to a message in ZScript)
Usage: ZHairGenEngine.exe [base_dir]      (default C:/ZHairGen)
"""
import os
import re
import shutil
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hairgen  # noqa: E402

NAME_RE = re.compile(r"^ZHair_(\d{3})$")


def read_job(path):
    job = {}
    with open(path, "r", encoding="latin-1") as f:
        for line in f:
            line = line.strip()
            if "=" in line:
                k, v = line.split("=", 1)
                job[k.strip().lower()] = v.strip()
    return job


def next_name(state_dir):
    used = set()
    for fn in os.listdir(state_dir):
        m = NAME_RE.match(os.path.splitext(fn)[0])
        if m:
            used.add(int(m.group(1)))
    for i in range(1, 1000):
        if i not in used:
            return "ZHair_%03d" % i
    raise hairgen.HairError("FULL")


def clean_name(name):
    name = (name or "").strip().rstrip(".")
    # ZBrush may append a suffix like "ZHair_003.1" after duplicating
    m = re.match(r"^(ZHair_\d{3})", name)
    return m.group(1) if m else name


def run(base):
    job = read_job(os.path.join(base, "job.txt"))
    mode = job.get("mode", "").lower()
    state_dir = os.path.join(base, "state")
    out_dir = os.path.join(base, "out")
    os.makedirs(state_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    if mode == "grow":
        name = next_name(state_dir)
        scalp = os.path.join(state_dir, name + "_scalp.obj")
        mask = os.path.join(state_dir, name + "_mask.obj")
        shutil.copyfile(job["scalp"], scalp)
        shutil.copyfile(job["mask"], mask)
        out = os.path.join(out_dir, name + ".obj")
        try:
            info = hairgen.grow(scalp, mask, job, out, os.path.join(state_dir, name + ".json"))
        except Exception:
            for p in (scalp, mask):
                if os.path.exists(p):
                    os.remove(p)
            raise
    elif mode in ("update", "smooth", "regrow"):
        name = clean_name(job.get("name"))
        if not NAME_RE.match(name):
            raise hairgen.HairError("NOTHAIR", name)
        st = os.path.join(state_dir, name + ".json")
        out = os.path.join(out_dir, name + ".obj")
        if mode == "regrow":
            info = hairgen.regrow(job, out, st)
        else:
            sm = int(float(job.get("smoothpasses", "3"))) if mode == "smooth" else 0
            info = hairgen.update(job["hair"], job, out, st, smooth=sm)
    else:
        raise hairgen.HairError("BADJOB", mode)
    return name, info


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "C:/ZHairGen"
    report = os.path.join(base, "report.txt")
    log = os.path.join(base, "log.txt")
    t0 = time.time()
    try:
        name, info = run(base)
        line = "HG_OK %s\nstrands=%d verts=%d faces=%d seconds=%.1f\n" % (
            name, info["strands"], info["verts"], info["faces"], time.time() - t0)
    except hairgen.HairError as e:
        line = "HG_ER %s\n%s\n" % (e.code, e.detail)
    except Exception as e:  # noqa: BLE001
        line = "HG_ER CRASH\n%s\n" % (str(e).replace("\n", " ")[:200])
        with open(log, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")
    tmp = report + ".tmp"
    # LF only: ZScript reads line 2 at a byte offset computed from line 1
    with open(tmp, "w", encoding="ascii", errors="replace", newline="\n") as f:
        f.write(line)
    os.replace(tmp, report)


if __name__ == "__main__":
    main()
