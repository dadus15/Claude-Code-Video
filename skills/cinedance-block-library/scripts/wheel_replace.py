#!/usr/bin/env python3
"""wheel_replace.py — put the real product wheel (from a studio render) onto a generated shot.

AI video models cannot be trusted to keep a wheel design exact. Car commercials solve this
with wheel replacement; this is a 2D version for parked-car shots (wheel not rotating):

  1. find the rim's outer edge (bright rim lip -> dark tyre) as an ellipse, in the render
     crop and in every frame of the shot (radial edge search + robust ellipse fit)
  2. smooth the per-frame ellipse over time (no jitter)
  3. warp the render wheel onto it with the affine map ellipse_render -> ellipse_frame
  4. match brightness to the shot (L* mean/std inside the rim) and carry the shot's own
     light changes (dappled sun) by a low-frequency luminance ratio
  5. composite inside the rim ellipse with a soft edge; the tyre stays from the shot

Usage:
  python3 wheel_replace.py shot.mp4 out.mp4 --render wheel_crop.png --render-ellipse CX CY R
                           --guess CX CY R [--debug dir] [--crf 14]

  --render-ellipse / --guess: approximate centre and outer-rim radius (px) in the render crop
  and in frame 0 of the shot; the tool refines both and tracks the rim through the shot.
"""
import argparse, os, subprocess
import numpy as np
import cv2


def rim_ellipse(img, cx, cy, r, n=180, lo=0.75, hi=1.25):
    """Outer rim edge: along each ray the strongest bright->dark step between lo*r and hi*r."""
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2)
    h, w = g.shape
    pts, score = [], []
    rs = np.linspace(lo * r, hi * r, int((hi - lo) * r) + 2)
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        xs, ys = cx + rs * np.cos(a), cy + rs * np.sin(a)
        ok = (xs >= 1) & (xs < w - 2) & (ys >= 1) & (ys < h - 2)
        if ok.sum() < 6:
            continue
        v = cv2.remap(g, xs[ok].astype(np.float32)[None], ys[ok].astype(np.float32)[None], cv2.INTER_LINEAR)[0]
        d = v[:-2] - v[2:]                      # bright (inside) -> dark (outside)
        i = int(np.argmax(d))
        if d[i] < 12:
            continue
        pts.append((xs[ok][i + 1], ys[ok][i + 1])); score.append(d[i])
    pts = np.array(pts, np.float32)
    if len(pts) < 20:
        return None
    # robust fit: iteratively drop the worst residuals (ground contact, caliper edges ...)
    keep = np.ones(len(pts), bool)
    for _ in range(4):
        (ex, ey), (ma, mi), ang = cv2.fitEllipse(pts[keep])
        t = np.deg2rad(ang)
        x, y = pts[:, 0] - ex, pts[:, 1] - ey
        u = (x * np.cos(t) + y * np.sin(t)) / (ma / 2)
        v = (-x * np.sin(t) + y * np.cos(t)) / (mi / 2)
        res = np.abs(np.hypot(u, v) - 1)
        keep = res < max(np.percentile(res, 75), 0.02)
    return (ex, ey, ma / 2, mi / 2, ang)


def ell_affine(src, dst):
    """Affine map taking ellipse src onto ellipse dst (axes aligned to each other)."""
    def M(e):
        cx, cy, a, b, ang = e
        t = np.deg2rad(ang)
        R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        return R @ np.diag([a, b]), np.array([cx, cy])
    Ms, cs = M(src)
    Md, cd = M(dst)
    # Any rotation of the unit circle maps one ellipse onto the other: pick the one whose
    # overall map has the least rotation, so the wheel is never spun (caliper stays put).
    Msi = np.linalg.inv(Ms)
    best, A = None, None
    for th in np.deg2rad(np.arange(0, 360, 1.0)):
        Rt = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        C = Md @ Rt @ Msi
        if np.linalg.det(C) <= 0:
            continue
        U, _, Vt = np.linalg.svd(C)
        rot = abs(np.arctan2((U @ Vt)[1, 0], (U @ Vt)[0, 0]))
        if best is None or rot < best:
            best, A = rot, C
    return np.hstack([A, (cd - A @ cs)[:, None]]).astype(np.float32)


def smooth(arr, sigma):
    k = int(3 * sigma)
    t = np.arange(-k, k + 1)
    g = np.exp(-t ** 2 / (2 * sigma ** 2)); g /= g.sum()
    out = np.empty_like(arr)
    for j in range(arr.shape[1]):
        out[:, j] = np.convolve(np.pad(arr[:, j], (k, k), mode="edge"), g, mode="valid")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--render", required=True)
    ap.add_argument("--render-ellipse", nargs=3, type=float, required=True)
    ap.add_argument("--guess", nargs=3, type=float, required=True)
    ap.add_argument("--sigma", type=float, default=3.0)
    ap.add_argument("--crf", type=int, default=14)
    ap.add_argument("--debug")
    a = ap.parse_args()

    rnd = cv2.imread(a.render)
    er = rim_ellipse(rnd, *a.render_ellipse)
    print("render rim ellipse:", np.round(er, 1))

    cap = cv2.VideoCapture(a.inp)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    h, w = frames[0].shape[:2]

    # track the rim frame by frame (each fit seeded by the previous one)
    ells, cur = [], tuple(a.guess)
    for f in frames:
        e = rim_ellipse(f, cur[0], cur[1], cur[2])
        if e is None or abs(e[2] / max(e[3], 1) - 1) > 0.6:
            e = ells[-1] if ells else None
        if e is None:
            raise SystemExit("rim not found in frame 0: adjust --guess")
        ells.append(e)
        cur = (e[0], e[1], (e[2] + e[3]) / 2)
    E = np.array(ells, np.float64)
    # angles: keep continuity (fitEllipse returns 0..180); near-circles make the angle unstable,
    # so smooth a,b,angle together via the 2x2 shape matrix instead of the raw angle
    S = []
    for cx, cy, ea, eb, ang in E:
        t = np.deg2rad(ang)
        R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        Q = R @ np.diag([ea * ea, eb * eb]) @ R.T
        S.append([cx, cy, Q[0, 0], Q[0, 1], Q[1, 1]])
    S = smooth(np.array(S), a.sigma)
    sm = []
    for cx, cy, q00, q01, q11 in S:
        vals, vecs = np.linalg.eigh(np.array([[q00, q01], [q01, q11]]))
        ang = np.degrees(np.arctan2(vecs[1, 1], vecs[0, 1]))
        sm.append((cx, cy, np.sqrt(vals[1]), np.sqrt(vals[0]), ang))
    print("frame-0 rim ellipse:", np.round(sm[0], 1), " rim jitter (raw px, median):",
          round(float(np.median(np.abs(E[1:, :2] - E[:-1, :2]))), 2))

    # brightness match, measured on frame 0
    def inner_mask(e, scale, shape):
        m = np.zeros(shape[:2], np.uint8)
        cv2.ellipse(m, ((e[0], e[1]), (2 * e[2] * scale, 2 * e[3] * scale), e[4]), 255, -1)
        return m
    M0 = ell_affine(er, sm[0])
    warped0 = cv2.warpAffine(rnd, M0, (w, h), flags=cv2.INTER_AREA)
    m0 = inner_mask(sm[0], 0.9, frames[0].shape) > 0
    lab_g = cv2.cvtColor(frames[0], cv2.COLOR_BGR2LAB).astype(np.float32)[m0]
    lab_r = cv2.cvtColor(warped0, cv2.COLOR_BGR2LAB).astype(np.float32)[m0]
    gain = lab_g[:, 0].std() / max(lab_r[:, 0].std(), 1e-3)
    gain = float(np.clip(gain, 0.75, 1.35))
    off = lab_g[:, 0].mean() - lab_r[:, 0].mean() * gain
    ab_shift = (lab_g[:, 1:].mean(0) - lab_r[:, 1:].mean(0)) * 0.5
    print(f"light match: L*gain {gain:.2f} offset {off:.1f}  ab shift {np.round(ab_shift, 1)}")
    base_L = cv2.GaussianBlur(lab_g[:, 0].reshape(-1), (1, 1), 0).mean()

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                            "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", str(a.crf), "-preset", "slow",
                            "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
    if a.debug:
        os.makedirs(a.debug, exist_ok=True)
    rng = np.random.default_rng(3)
    for i, f in enumerate(frames):
        e = sm[i]
        M = ell_affine(er, e)
        # warpAffine does not antialias when shrinking: prefilter the render for this scale,
        # otherwise the drilled disc and spoke edges alias into a speckled mesh on small wheels
        sc = (e[2] + e[3]) / (er[2] + er[3])
        src = cv2.GaussianBlur(rnd, (0, 0), 0.5 / sc) if sc < 0.8 else rnd
        wr = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        lab = cv2.cvtColor(wr, cv2.COLOR_BGR2LAB).astype(np.float32)
        lab[..., 0] = lab[..., 0] * gain + off
        lab[..., 1:] += ab_shift
        # carry the shot's own light changes (sun flicker through leaves) at low frequency
        mi = inner_mask(e, 0.9, f.shape) > 0
        gl = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)[..., 0]
        ratio = (gl[mi].mean() + 1) / (base_L + 1)
        lab[..., 0] *= float(np.clip(ratio, 0.8, 1.25))
        wr = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
        # match the shot's softness: a touch of blur + the shot's own grain
        wr = cv2.GaussianBlur(wr, (0, 0), 0.6)
        mask = inner_mask(e, 1.0, f.shape).astype(np.float32) / 255
        mask = cv2.GaussianBlur(mask, (0, 0), 1.2)[..., None]
        # grain like the shot's (robust level from the original, but never its picture content)
        hf = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        hf = hf - cv2.GaussianBlur(hf, (0, 0), 1.0)
        lvl = 1.4826 * np.median(np.abs(hf[mi])) if mi.any() else 1.5
        lvl = min(lvl, 2.0)  # small wheels: the median picks up spoke detail, not sensor grain
        noise = rng.standard_normal((h, w)).astype(np.float32) * lvl * 0.55
        out = f.astype(np.float32) * (1 - mask) + (wr.astype(np.float32) + noise[..., None]) * mask
        out = np.clip(out, 0, 255).astype(np.uint8)
        enc.stdin.write(out.tobytes())
        if a.debug and i in (0, len(frames) // 2, len(frames) - 1):
            dbg = f.copy()
            cv2.ellipse(dbg, ((E[i][0], E[i][1]), (2 * E[i][2], 2 * E[i][3]), E[i][4]), (0, 0, 255), 1)
            cv2.ellipse(dbg, ((e[0], e[1]), (2 * e[2], 2 * e[3]), e[4]), (0, 255, 0), 1)
            cv2.imwrite(f"{a.debug}/fit_{i:03d}.png", dbg)
            cv2.imwrite(f"{a.debug}/out_{i:03d}.png", out)
    enc.stdin.close(); enc.wait()
    print("wrote", a.out)


if __name__ == "__main__":
    main()
