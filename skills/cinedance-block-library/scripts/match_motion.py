#!/usr/bin/env python3
"""match_motion.py — compare a generated shot's camera motion with a reference shot.

Both inputs are frames.csv files from analyze_reference.py (or videos, which are analysed
first). Prints direction, speed (% of frame width per second), zoom (%/s) and parallax for
each, plus a verdict per metric.

Usage:
  python3 match_motion.py ref.mp4|ref_frames.csv REF_IN REF_OUT  gen.mp4|gen_frames.csv GEN_IN GEN_OUT
  (times in seconds of each file)
"""
import csv, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent


def frames_csv(p):
    p = Path(p)
    if p.suffix == ".csv":
        return p
    out = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(HERE / "analyze_reference.py"), str(p), str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    return out / "frames.csv"


def stats(csvp, a, b, width):
    r = [x for x in csv.DictReader(open(csvp)) if x["dx"] and a <= float(x["t"]) < b]
    t = np.array([float(x["t"]) for x in r])
    fps = 1 / np.median(np.diff(t)) if len(t) > 2 else 24
    dx = np.array([float(x["dx"]) for x in r])
    sc = np.array([float(x["scale"]) for x in r])
    par = np.array([float(x["parallax"]) for x in r if x["parallax"]])
    return dict(speed=float(np.median(dx)) / width * 100 * fps,   # signed: + image moves right (camera left)
                zoom=float(np.median(sc) - 1) * 100 * fps,
                parallax=float(np.median(par)) if len(par) else 0.0,
                steady=float(np.std(dx) / (abs(np.mean(dx)) + 1e-6)))


def width_of(csvp):
    # analyze_reference.py measures motion on frames resized to AW px wide
    return 360


def main():
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    rc, gc = frames_csv(sys.argv[1]), frames_csv(sys.argv[4])
    R = stats(rc, float(sys.argv[2]), float(sys.argv[3]), width_of(rc))
    G = stats(gc, float(sys.argv[5]), float(sys.argv[6]), width_of(gc))
    def dirn(v):
        return "camera RIGHT (image moves left)" if v < -0.3 else "camera LEFT (image moves right)" if v > 0.3 else "no lateral move"
    print(f"{'':10s} {'reference':>34s} {'generated':>34s}")
    print(f"{'direction':10s} {dirn(R['speed']):>34s} {dirn(G['speed']):>34s}  {'OK' if np.sign(R['speed']) == np.sign(G['speed']) or abs(R['speed']) < 0.3 else 'WRONG'}")
    print(f"{'speed %W/s':10s} {abs(R['speed']):34.1f} {abs(G['speed']):34.1f}  ratio {abs(G['speed']) / max(abs(R['speed']), 1e-3):.2f}")
    print(f"{'zoom %/s':10s} {R['zoom']:34.2f} {G['zoom']:34.2f}")
    print(f"{'parallax':10s} {R['parallax']:34.2f} {G['parallax']:34.2f}")


if __name__ == "__main__":
    main()
