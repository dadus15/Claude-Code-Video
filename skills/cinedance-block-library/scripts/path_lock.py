#!/usr/bin/env python3
"""path_lock.py — give a generated shot the reference shot's exact camera motion and frame rate.

AI clips move at their own pace (eased, too slow, uneven) and at 24 fps. Speeding them up in
the edit by frame skipping/blending makes the motion judder and ghost. This tool instead:

  1. measures the clip's global camera path (LK flow + similarity, per frame)
  2. reads the reference shot's measured path (frames.csv from analyze_reference.py)
  3. re-times the clip so that its progress along the dominant move (pan/slide or push)
     follows the reference curve exactly (constant slider speed stays constant, eases stay eases)
  4. renders at the reference frame rate (e.g. 30 fps): every output frame is the nearest real
     source frame, shifted/scaled by the sub-frame difference between where it is and where the
     reference camera is at that instant -> global motion is exactly the reference path, no
     blended ghost frames; local motion (parallax, leaves) keeps real frames
  5. adds 180-degree-shutter motion blur along the camera's velocity

Usage:
  python3 path_lock.py src.mp4 out.mp4 --ref-csv frames.csv --ref-in 1.85 --ref-out 4.70
         [--src-in 0.0] [--fps 30] [--dur 2.93] [--report]
  Without --ref-csv the clip is only converted to --fps along its own smoothed path.
"""
import argparse, csv, subprocess, sys
import numpy as np
import cv2

AW = 360  # analyze_reference.py measures dx/dy on frames this wide


def read(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    fr = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        fr.append(f)
    return fr, fps


def pair(a, b):
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b))
    p0 = cv2.goodFeaturesToTrack(ga, 800, 0.01, 7)
    if p0 is None or len(p0) < 12:
        return 0.0, 0.0, 0.0
    p1, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p0, None, winSize=(21, 21), maxLevel=3)
    m = st.ravel() == 1
    h, w = ga.shape
    c = np.array([w / 2, h / 2], np.float32)
    A, _ = cv2.estimateAffinePartial2D(p0[m] - c, p1[m] - c, method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if A is None:
        return 0.0, 0.0, 0.0
    return float(A[0, 2]) / w, float(A[1, 2]) / w, float(np.log(np.hypot(A[0, 0], A[1, 0])))


class Interp:
    """Source frame at a fractional index via dense optical flow (DIS), both directions.
    Every layer moves by its own flow, so parallax stays coherent when the clip is re-timed."""
    def __init__(self, frames):
        self.f = frames
        self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.cache = {}
        h, w = frames[0].shape[:2]
        self.gx, self.gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))

    def flows(self, i):
        if i not in self.cache:
            g0, g1 = (cv2.cvtColor(self.f[j], cv2.COLOR_BGR2GRAY) for j in (i, i + 1))
            self.cache = {k: v for k, v in self.cache.items() if k >= i - 1}
            self.cache[i] = (self.dis.calc(g0, g1, None), self.dis.calc(g1, g0, None))
        return self.cache[i]

    def at(self, t):
        i = int(np.floor(t)); a = np.float32(t - i)
        if i >= len(self.f) - 1:
            return self.f[-1]
        if a < 0.02:
            return self.f[i]
        if a > 0.98:
            return self.f[i + 1]
        F01, F10 = self.flows(i)
        w0 = cv2.remap(self.f[i], self.gx - a * F01[..., 0], self.gy - a * F01[..., 1],
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        w1 = cv2.remap(self.f[i + 1], self.gx - (1 - a) * F10[..., 0], self.gy - (1 - a) * F10[..., 1],
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return cv2.addWeighted(w0, float(1 - a), w1, float(a), 0)


def gsm(x, s):
    if s <= 0:
        return x
    k = int(3 * s); t = np.arange(-k, k + 1); g = np.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    return np.convolve(np.pad(x, (k, k), mode="edge"), g, mode="valid")


def ref_path(csvp, a, b):
    rows = [r for r in csv.DictReader(open(csvp)) if r["dx"] and a <= float(r["t"]) < b]
    t = np.array([float(r["t"]) for r in rows])
    d = np.array([[float(r["dx"]) / AW, float(r["dy"]) / AW, np.log(float(r["scale"]))] for r in rows])
    P = np.vstack([np.zeros(3), np.cumsum(d, axis=0)])
    fps = 1 / np.median(np.diff(t))
    return P, fps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--ref-csv"); ap.add_argument("--ref-in", type=float); ap.add_argument("--ref-out", type=float)
    ap.add_argument("--src-in", type=float, default=0.0)
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--dur", type=float, help="output length (s); default = reference shot length")
    ap.add_argument("--ref-smooth", type=float, default=1.5, help="frames; 0 = copy the reference's micro-motion too")
    ap.add_argument("--blur", type=float, default=0.5, help="shutter fraction for motion blur (0.5 = 180 deg)")
    ap.add_argument("--speed", type=float, default=1.0, help="constant speed factor (no --ref-csv)")
    ap.add_argument("--no-correct", action="store_true", help="re-time + interpolate only, no global warp")
    ap.add_argument("--lock", choices=["dominant", "all"], default="dominant")
    ap.add_argument("--crf", type=int, default=14)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()

    fr, sfps = read(a.src)
    i0 = int(round(a.src_in * sfps))
    fr = fr[i0:]
    h, w = fr[0].shape[:2]
    d = np.array([pair(fr[i], fr[i + 1]) for i in range(len(fr) - 1)])
    Ps = np.vstack([np.zeros(3), np.cumsum(d, axis=0)])           # source path, per source frame
    Pss = np.column_stack([gsm(Ps[:, j], 2.0) for j in range(3)])  # smoothed (for timing only)

    if a.ref_csv:
        Pr, rfps = ref_path(a.ref_csv, a.ref_in, a.ref_out)
        dur = a.dur or (a.ref_out - a.ref_in)
        n = int(round(dur * a.fps))
        tr = np.arange(len(Pr)) / rfps
        to = np.arange(n) / a.fps
        Pt = np.column_stack([np.interp(to, tr, gsm(Pr[:, j], a.ref_smooth)) for j in range(3)])
        # dominant axis: compare lateral travel with push travel (edge displacement ~ half the scale change)
        travel = [abs(Pt[-1, 0] - Pt[0, 0]), abs(Pt[-1, 1] - Pt[0, 1]), abs(Pt[-1, 2] - Pt[0, 2]) * 0.5]
        ax = int(np.argmax(travel))
        sgn_r = np.sign(Pt[-1, ax] - Pt[0, ax]); sgn_s = np.sign(Pss[-1, ax] - Pss[0, ax])
        if sgn_r != sgn_s:
            sys.exit(f"source moves the opposite way on axis {'xyz'[ax]}: path lock cannot fix direction")
        prog_s = np.maximum.accumulate((Pss[:, ax] - Pss[0, ax]) * sgn_s)
        prog_r = (Pt[:, ax] - Pt[0, ax]) * sgn_r
        if prog_r[-1] > prog_s[-1]:
            print(f"  WARNING: source travels only {prog_s[-1] / prog_r[-1] * 100:.0f}% of the reference move "
                  f"on axis {'xyz'[ax]}; the rest is made up by warping (check the overscan)")
        tau = np.interp(prog_r, prog_s + np.arange(len(prog_s)) * 1e-7, np.arange(len(prog_s)))
        # dominant axis follows the reference exactly; the other axes keep the clip's own
        # (smoothed) motion unless --lock all
        target = np.column_stack([np.interp(tau, np.arange(len(Pss)), Pss[:, j]) for j in range(3)])
        lock = range(3) if a.lock == "all" else [ax]
        for j in lock:
            target[:, j] = Pt[:, j] - Pt[0, j] + Pss[0, j]
        print(f"  dominant axis {'xyz'[ax]} locked to the reference" + (" (all axes)" if a.lock == "all" else ""))
    else:
        dur = a.dur or (len(fr) - 1) / sfps
        n = int(round(dur * a.fps))
        tau = np.arange(n) * sfps / a.fps * a.speed
        target = np.column_stack([np.interp(tau, np.arange(len(Pss)), Pss[:, j]) for j in range(3)])

    tau = np.clip(tau, 0, len(fr) - 1)
    k = np.round(tau).astype(int)
    cur = np.column_stack([np.interp(tau, np.arange(len(Ps)), Ps[:, j]) for j in range(3)])
    corr = target - cur                         # what each interpolated source frame still needs
    if a.no_correct:
        corr[:] = 0.0
    ip = Interp(fr)
    need = np.max(np.abs(corr[:, :2])) * w * 2 / w + np.max(np.abs(corr[:, 2]))
    margin = float(np.clip(1.0 + need + 0.01, 1.02, 1.15))
    vel = np.gradient(target[:, :2], axis=0) * w  # px per output frame
    print(f"  {len(fr)} src fr @ {sfps:g} -> {n} fr @ {a.fps:g}; src frames used {k[0]}..{k[-1]} "
          f"(speed x{(k[-1] - k[0]) / max(n - 1, 1) * a.fps / sfps:.2f}); overscan {margin:.3f}")
    if margin >= 1.15:
        print("  WARNING: correction is large; the source move is too far from the reference")

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                            "-r", f"{a.fps:g}", "-i", "-", "-c:v", "libx264", "-crf", str(a.crf), "-preset", "slow",
                            "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
    cx, cy = w / 2, h / 2
    for j in range(n):
        dx, dy, dl = corr[j]
        s = np.exp(dl) * margin
        M = np.float32([[s, 0, (1 - s) * cx + dx * w], [0, s, (1 - s) * cy + dy * w]])
        img = cv2.warpAffine(ip.at(tau[j]), M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        L = float(np.hypot(*vel[j])) * a.blur
        if L > 0.8:
            ksz = int(np.ceil(L)) | 1
            ker = np.zeros((ksz, ksz), np.float32)
            ang = np.arctan2(vel[j][1], vel[j][0])
            c = ksz // 2
            cv2.line(ker, (int(round(c - np.cos(ang) * L / 2)), int(round(c - np.sin(ang) * L / 2))),
                     (int(round(c + np.cos(ang) * L / 2)), int(round(c + np.sin(ang) * L / 2))), 1.0, 1)
            ker /= ker.sum()
            img = cv2.filter2D(img, -1, ker)
        enc.stdin.write(img.tobytes())
    enc.stdin.close(); enc.wait()
    print("  wrote", a.out)


if __name__ == "__main__":
    main()
