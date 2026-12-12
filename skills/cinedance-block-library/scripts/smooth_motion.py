#!/usr/bin/env python3
"""smooth_motion.py — remove the once-per-second "pulse" from AI video (Seedance etc.).

Generated clips are built from temporal chunks; at every chunk boundary (often every
24 frames) the virtual camera jumps a little: a scale/position hitch that reads as
"not a real camera". This tool works like gimbal/Resolve stabilisation:

  1. per frame pair: LK optical flow + estimateAffinePartial2D (RANSAC) → dx, dy, log-scale, rot
  2. accumulate the camera path, low-pass it (gaussian, sigma in frames)
  3. warp each frame by (smoothed − raw) about the centre, with a small fixed overscan
     so edges never show.

The intended move (push, slide, pan) survives; only high-frequency hitches are removed.

Usage:
  python3 smooth_motion.py in.mp4 out.mp4 [--sigma 6] [--margin 1.03] [--crf 16] [--report] [--phase N]

--report prints the hitch ratio (motion on frames k*24 vs the rest) before/after.
Do not use on shots with real camera shake you want to keep, or where a moving subject
fills most of the frame (RANSAC would follow the subject).
"""
import argparse, subprocess, sys
import numpy as np
import cv2


def read_frames(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    fr = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        fr.append(f)
    return fr, fps


def pair_motion(a, b):
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    p0 = cv2.goodFeaturesToTrack(ga, 600, 0.01, 8)
    if p0 is None or len(p0) < 12:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    p1, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p0, None, winSize=(21, 21), maxLevel=3)
    m = st.ravel() == 1
    if m.sum() < 12:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    h, w = ga.shape
    c = np.array([w / 2, h / 2], np.float32)
    A, inl = cv2.estimateAffinePartial2D(p0[m] - c, p1[m] - c, method=cv2.RANSAC,
                                         ransacReprojThreshold=1.5)
    if A is None:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    s = float(np.hypot(A[0, 0], A[1, 0]))
    r = float(np.arctan2(A[1, 0], A[0, 0]))
    return float(A[0, 2]), float(A[1, 2]), float(np.log(s)), r, float(inl.mean())


def gauss_smooth(x, sigma):
    if sigma <= 0:
        return x.copy()
    k = int(3 * sigma)
    t = np.arange(-k, k + 1)
    g = np.exp(-t ** 2 / (2 * sigma ** 2)); g /= g.sum()
    xp = np.pad(x, (k, k), mode="reflect")  # reflect keeps start/end slopes sane
    return np.convolve(xp, g, mode="valid")


def hitch_ratio(mot, period=24, phase=0):
    ls = np.abs(mot[:, 2]); tr = np.hypot(mot[:, 0], mot[:, 1])
    idx = np.arange(1, len(mot) + 1)  # motion i is between frame i and i+1 → lands on frame i+1
    on = (idx + phase) % period == 0
    def r(v):
        return float(v[on].mean() / max(v[~on].mean(), 1e-9)) if on.any() else float("nan")
    # hitch = deviation from local trend, so a steady push doesn't count
    def dev(v):
        return np.abs(v - gauss_smooth(v, 3))
    return r(dev(ls)), r(dev(tr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--sigma", type=float, default=6.0)
    ap.add_argument("--margin", type=float, default=1.03)
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--phase", type=int, default=0, help="frames trimmed off the start of the original clip (keeps k*24 boundaries aligned)")
    a = ap.parse_args()

    fr, fps = read_frames(a.inp)
    if len(fr) < 3:
        sys.exit("too few frames")
    h, w = fr[0].shape[:2]
    mot = np.array([pair_motion(fr[i], fr[i + 1]) for i in range(len(fr) - 1)])
    # cumulative path (small-motion approximation: components add)
    path = np.vstack([np.zeros(4), np.cumsum(mot[:, :4], axis=0)])
    smooth = np.column_stack([gauss_smooth(path[:, j], a.sigma) for j in range(4)])
    corr = smooth - path  # what to add to each frame to put it on the smooth path

    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                          "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-", "-c:v", "libx264",
                          "-crf", str(a.crf), "-preset", "slow", "-pix_fmt", "yuv420p", a.out],
                         stdin=subprocess.PIPE)
    cx, cy = w / 2, h / 2
    max_c = 0.0
    for i, f in enumerate(fr):
        dx, dy, dls, dr = corr[i]
        s = np.exp(dls) * a.margin
        M = cv2.getRotationMatrix2D((cx, cy), np.degrees(dr), s)
        M[0, 2] += dx; M[1, 2] += dy
        max_c = max(max_c, abs(dx), abs(dy))
        out = cv2.warpAffine(f, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        p.stdin.write(out.tobytes())
    p.stdin.close(); p.wait()

    edge = (a.margin - 1) * min(w, h) / 2
    msg = f"{a.inp} → {a.out}: {len(fr)} fr, max shift corr {max_c:.1f}px (overscan covers ~{edge:.1f}px)"
    if max_c > edge:
        msg += "  WARNING: correction exceeds overscan, edges reflected — raise --margin or lower --sigma"
    print(msg)
    if a.report:
        fr2, _ = read_frames(a.out)
        mot2 = np.array([pair_motion(fr2[i], fr2[i + 1]) for i in range(len(fr2) - 1)])
        b = hitch_ratio(mot, phase=a.phase); c = hitch_ratio(mot2, phase=a.phase)
        print(f"  hitch ratio (scale, translate) on k*24 frames: before {b[0]:.2f}/{b[1]:.2f}  after {c[0]:.2f}/{c[1]:.2f}  (1.0 = no pulse)")


if __name__ == "__main__":
    main()
