#!/usr/bin/env python3
"""smoothness.py — how fluid is a camera move, layer by layer (what the eye sees).

For every frame pair: dense optical flow (DIS); median flow of the near layer (bottom third)
and the far layer (top third). Reports per layer: mean speed (% of frame width per second),
jitter = high-frequency deviation of the per-frame velocity from its smoothed curve
(% W/s, and relative to speed), and judder = per-frame step size (% W). Lower jitter = smoother.

Usage: python3 smoothness.py clip.mp4 [t_in t_out] [--crop x y w h]
"""
import argparse
import numpy as np
import cv2


def gs(x, s=4):
    k = int(3 * s); t = np.arange(-k, k + 1); g = np.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    return np.convolve(np.pad(x, (k, k), mode="edge"), g, mode="valid")


def measure(path, t0=0.0, t1=1e9, crop=None, aw=360):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    prev, near, far, k = None, [], [], 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        t = k / fps; k += 1
        if t < t0 or t > t1:
            continue
        if crop:
            x, y, w, h = crop; f = f[y:y + h, x:x + w]
        h, w = f.shape[:2]
        g = cv2.cvtColor(cv2.resize(f, (aw, int(h * aw / w)), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            fl = dis.calc(prev, g, None)
            H = fl.shape[0]
            near.append(np.median(fl[2 * H // 3:].reshape(-1, 2), axis=0))
            far.append(np.median(fl[:H // 3].reshape(-1, 2), axis=0))
        prev = g
    out = {}
    for name, arr in (("near", np.array(near)), ("far", np.array(far))):
        v = arr / aw * 100 * fps                  # % W per second
        sp = np.hypot(v[:, 0], v[:, 1])
        dev = np.hypot(v[:, 0] - gs(v[:, 0]), v[:, 1] - gs(v[:, 1]))
        out[name] = dict(speed=float(np.median(sp)), jitter=float(np.median(dev)),
                         rel=float(np.median(dev) / max(np.median(sp), 0.3)),
                         step=float(np.median(np.hypot(arr[:, 0], arr[:, 1])) / aw * 100))
    out["fps"] = fps
    out["parallax"] = out["near"]["speed"] / max(out["far"]["speed"], 0.05)
    return out


def fmt(o):
    n, f = o["near"], o["far"]
    return (f"near {n['speed']:5.1f}%W/s jit {n['jitter']:4.2f} ({n['rel']:.2f}) | far {f['speed']:5.1f} jit {f['jitter']:4.2f} "
            f"({f['rel']:.2f}) | near/far {o['parallax']:.2f} | step {n['step']:.2f}%W @ {o['fps']:.0f}fps")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("t", nargs="*", type=float)
    ap.add_argument("--crop", nargs=4, type=int)
    a = ap.parse_args()
    t0, t1 = (a.t + [0.0, 1e9])[:2] if a.t else (0.0, 1e9)
    print(fmt(measure(a.clip, t0, t1, a.crop)))
