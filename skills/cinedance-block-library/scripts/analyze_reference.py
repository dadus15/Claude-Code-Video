#!/usr/bin/env python3
"""analyze_reference.py - frame-by-frame technical breakdown of a reference reel.

Measures, for every frame: cut boundaries, camera motion (translation, push/pull
scale, roll), parallax (foreground vs background speed -> truck/arc vs pan/tilt),
duplicate frames (cadence / conform), sharpness (motion-blur proxy) and tone/colour.
Then summarises every shot (length, move type, direction, speed in % of frame per
second, easing, speed changes = ramps) and every second of the reel.

Usage:  python3 analyze_reference.py reel.mp4 out_dir
Writes: out_dir/frames.csv, shots.json, seconds.csv, REPORT.md,
        out_dir/sheets/shot_XX.jpg (first/mid/last frame + speed curve),
        out_dir/sheets/seconds.jpg (one frame per second)
Requirements: ffmpeg/ffprobe, numpy, opencv-python-headless, pillow.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

AW = 360  # analysis width (px); motion is reported normalised to frame width


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate,avg_frame_rate,nb_frames,codec_name,pix_fmt,bit_rate:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True).stdout
    return json.loads(out)


def fr(s):
    a, b = s.split("/")
    return float(a) / float(b) if float(b) else 0.0


def motion(prev, cur):
    """Global similarity transform prev->cur plus per-region speeds for parallax."""
    pts = cv2.goodFeaturesToTrack(prev, 400, 0.01, 7)
    if pts is None or len(pts) < 12:
        return None
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=(21, 21), maxLevel=3)
    ok = st.ravel() == 1
    p0, p1 = pts[ok].reshape(-1, 2), nxt[ok].reshape(-1, 2)
    if len(p0) < 12:
        return None
    M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if M is None:
        return None
    s = float(np.hypot(M[0, 0], M[1, 0]))
    rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
    h, w = prev.shape
    # translation of the frame centre
    c = np.array([w / 2, h / 2])
    cc = M[:, :2] @ c + M[:, 2]
    dx, dy = float(cc[0] - c[0]), float(cc[1] - c[1])
    d = p1 - p0
    # parallax: horizontal speed of the lower third (near ground) vs upper third (far)
    low = d[p0[:, 1] > h * 0.66, 0]
    high = d[p0[:, 1] < h * 0.33, 0]
    par = float(np.median(low) - np.median(high)) if len(low) > 5 and len(high) > 5 else 0.0
    inlier = float(inl.mean()) if inl is not None else 0.0
    return dict(dx=dx, dy=dy, scale=s, rot=rot, parallax=par, inlier=inlier, n=len(p0))


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    meta = probe(src)
    st = meta["streams"][0]
    fps = fr(st["r_frame_rate"]) or fr(st["avg_frame_rate"])
    W0, H0 = st["width"], st["height"]
    cap = cv2.VideoCapture(str(src))
    rows, thumbs = [], {}
    prev_g, prev_hist, prev_small = None, None, None
    k = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        ah = int(round(f.shape[0] * AW / f.shape[1]))
        small = cv2.resize(f, (AW, ah), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
        L = lab[..., 0] * 100 / 255
        hist = cv2.calcHist([hsv], [0, 1], None, [24, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        r = dict(frame=k, t=round(k / fps, 4),
                 L_p1=float(np.percentile(L, 1)), L_p50=float(np.percentile(L, 50)), L_p99=float(np.percentile(L, 99)),
                 sat=float(hsv[..., 1].mean() / 255), a=float((lab[..., 1] - 128).mean()), b=float((lab[..., 2] - 128).mean()),
                 sharp=float(cv2.Laplacian(g, cv2.CV_32F).var()))
        if prev_g is not None:
            r["hist_d"] = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
            r["diff"] = float(np.abs(g.astype(np.float32) - prev_g.astype(np.float32)).mean())
            m = motion(prev_g, g)
            if m:
                r.update(m)
        rows.append(r)
        thumbs[k] = cv2.resize(f, (270, int(round(f.shape[0] * 270 / f.shape[1]))), interpolation=cv2.INTER_AREA)
        prev_g, prev_hist = g, hist
        k += 1
    n = len(rows)
    if n == 0:
        raise SystemExit("no frames decoded")
    # ---- cuts: histogram jump that also breaks tracking
    cuts = [0]
    for r in rows[1:]:
        hd = r.get("hist_d", 0)
        if hd > 0.45 or (hd > 0.25 and r.get("inlier", 1) < 0.35):
            if r["frame"] - cuts[-1] >= 3:
                cuts.append(r["frame"])
    cuts.append(n)
    # ---- duplicates (cadence)
    for r in rows:
        r["dup"] = int(r.get("diff", 99) < 0.35)
    unit = AW  # normalise motion to frame width
    shots = []
    for si in range(len(cuts) - 1):
        a, b = cuts[si], cuts[si + 1]
        seg = [r for r in rows[a + 1:b] if "dx" in r]
        dur = (b - a) / fps
        if not seg:
            shots.append(dict(shot=si + 1, start=round(a / fps, 3), end=round(b / fps, 3), frames=b - a, dur=round(dur, 3), move="unknown"))
            continue
        dx = np.array([r["dx"] for r in seg]) / unit * 100 * fps  # % of frame width per second
        dy = np.array([r["dy"] for r in seg]) / unit * 100 * fps
        sc = (np.array([r["scale"] for r in seg]) - 1) * 100 * fps  # % zoom per second
        rot = np.array([r["rot"] for r in seg]) * fps
        par = np.array([r["parallax"] for r in seg]) / unit * 100 * fps
        spd = np.hypot(dx, dy)
        med = lambda x: float(np.median(x))
        v, z = med(spd), med(sc)
        # classification
        if v < 0.6 and abs(z) < 0.25:
            move = "static (locked-off)"
        elif abs(z) >= 0.25 and abs(z) * 3 > v:
            move = "push-in / dolly-in" if z > 0 else "pull-out / dolly-out"
        else:
            horiz = abs(med(dx)) >= abs(med(dy))
            if horiz:
                d = "right" if med(dx) < 0 else "left"  # image moves left => camera trucks/pans right
                kind = "truck/slider or arc (parallax)" if abs(med(par)) > 0.35 * abs(med(dx)) else "pan (no parallax)"
                move = f"{kind}, camera moving {d}"
            else:
                d = "up" if med(dy) > 0 else "down"
                kind = "pedestal/crane (parallax)" if abs(med(par)) > 0.35 * abs(med(dy)) else "tilt"
                move = f"{kind}, camera moving {d}"
        # easing and ramps from the speed profile (translation + zoom combined)
        prof = np.hypot(spd, np.abs(sc) * 3)
        prof_s = np.convolve(prof, np.ones(5) / 5, mode="same") if len(prof) > 6 else prof
        m = max(float(np.median(prof_s)), 1e-6)
        q = max(2, len(prof_s) // 6)
        ease_in = float(np.mean(prof_s[:q])) < 0.6 * m
        ease_out = float(np.mean(prof_s[-q:])) < 0.6 * m
        ramp = float(np.max(prof_s)) / m if m > 0.5 else 1.0
        dups = sum(r["dup"] for r in rows[a + 1:b])
        shots.append(dict(
            shot=si + 1, start=round(a / fps, 3), end=round(b / fps, 3), frames=b - a, dur=round(dur, 3),
            move=move, speed_pct_w_per_s=round(v, 2), zoom_pct_per_s=round(z, 3), roll_deg_per_s=round(med(rot), 3),
            parallax_pct_w_per_s=round(med(par), 2), ease_in=ease_in, ease_out=ease_out,
            speed_peak_over_median=round(ramp, 2), duplicate_frames=int(dups),
            jitter_px=round(float(np.std(np.diff(np.array([r["dx"] for r in seg])))) if len(seg) > 3 else 0.0, 3),
            L_p50=round(float(np.mean([r["L_p50"] for r in rows[a:b]])), 1),
            L_p99=round(float(np.mean([r["L_p99"] for r in rows[a:b]])), 1),
            sat=round(float(np.mean([r["sat"] for r in rows[a:b]])), 3),
            sharp=round(float(np.mean([r["sharp"] for r in rows[a:b]])), 1)))
        # contact sheet: first / mid / last + speed curve
        idx = [a, (a + b - 1) // 2, b - 1]
        ims = [thumbs[i] for i in idx]
        hh = ims[0].shape[0]
        graph = np.full((hh, 270, 3), 255, np.uint8)
        if len(prof_s) > 1:
            pk = max(float(np.max(prof_s)), 1e-6)
            pts = [(int(i * 269 / (len(prof_s) - 1)), int(hh - 10 - (hh - 20) * p / pk)) for i, p in enumerate(prof_s)]
            for p0, p1 in zip(pts[:-1], pts[1:]):
                cv2.line(graph, p0, p1, (40, 40, 200), 2)
        cv2.putText(graph, f"shot {si + 1}  {dur:.2f}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
        cv2.putText(graph, "speed profile", (8, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 80, 80), 1)
        cv2.imwrite(str(out / "sheets" / f"shot_{si + 1:02d}.jpg"), np.hstack(ims + [graph]))
    # ---- per second
    secs = []
    for s in range(int(np.ceil(n / fps))):
        seg = [r for r in rows if s <= r["t"] < s + 1]
        mv = [r for r in seg if "dx" in r]
        shot_ids = sorted({next(i + 1 for i in range(len(cuts) - 1) if cuts[i] <= r["frame"] < cuts[i + 1]) for r in seg})
        secs.append(dict(second=s, shots=" ".join(map(str, shot_ids)),
                         cuts_in_second=sum(1 for c in cuts[1:-1] if s <= c / fps < s + 1),
                         speed_pct_w=round(float(np.median([np.hypot(r["dx"], r["dy"]) for r in mv]) / unit * 100 * fps), 2) if mv else 0,
                         zoom_pct=round(float(np.median([r["scale"] - 1 for r in mv]) * 100 * fps), 3) if mv else 0,
                         L_p50=round(float(np.mean([r["L_p50"] for r in seg])), 1), sat=round(float(np.mean([r["sat"] for r in seg])), 3),
                         dup_frames=sum(r["dup"] for r in seg)))
    # per-second strip
    tiles = [thumbs[min(int(s * fps), n - 1)] for s in range(len(secs))]
    if tiles:
        cols = 8
        th, tw = tiles[0].shape[:2]
        rows_n = int(np.ceil(len(tiles) / cols))
        sheet = np.full((rows_n * th, cols * tw, 3), 0, np.uint8)
        for i, t in enumerate(tiles):
            y, x = (i // cols) * th, (i % cols) * tw
            sheet[y:y + t.shape[0], x:x + tw] = t[:th]
            cv2.putText(sheet, f"{i}s", (x + 6, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imwrite(str(out / "sheets" / "seconds.jpg"), sheet)
    # ---- write
    keys = sorted({k for r in rows for k in r}, key=lambda x: (x not in ("frame", "t"), x))
    with open(out / "frames.csv", "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=keys)
        wtr.writeheader()
        wtr.writerows(rows)
    with open(out / "seconds.csv", "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=list(secs[0].keys()))
        wtr.writeheader()
        wtr.writerows(secs)
    json.dump(dict(source=str(src.name), probe=meta, fps=fps, frames=n, cuts=cuts, shots=shots),
              open(out / "shots.json", "w"), indent=2)
    dup_total = sum(r["dup"] for r in rows)
    lines = [f"# Reference breakdown — {src.name}", "",
             f"- {W0}×{H0}, {fps:.3f} fps, {n} frames, {n / fps:.2f} s, codec {st.get('codec_name')} {st.get('pix_fmt')}",
             f"- {len(shots)} shots, average {np.mean([s['dur'] for s in shots]):.2f} s; cuts at (s): "
             + ", ".join(f"{c / fps:.2f}" for c in cuts[1:-1]),
             f"- duplicate frames: {dup_total} ({100 * dup_total / max(n, 1):.1f} %) — repeats on moving shots mean a conform/cadence mismatch",
             "", "| # | in–out (s) | dur | move | speed %W/s | zoom %/s | roll °/s | parallax | ease in/out | peak/median | dups | L50 / L99 | sat |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in shots:
        lines.append(f"| {s['shot']} | {s['start']:.2f}–{s['end']:.2f} | {s['dur']:.2f} | {s['move']} | {s.get('speed_pct_w_per_s', '')} | "
                     f"{s.get('zoom_pct_per_s', '')} | {s.get('roll_deg_per_s', '')} | {s.get('parallax_pct_w_per_s', '')} | "
                     f"{'Y' if s.get('ease_in') else 'n'}/{'Y' if s.get('ease_out') else 'n'} | {s.get('speed_peak_over_median', '')} | "
                     f"{s.get('duplicate_frames', '')} | {s.get('L_p50', '')} / {s.get('L_p99', '')} | {s.get('sat', '')} |")
    lines += ["", "Units: speed and parallax in % of frame width per second; zoom in % scale change per second "
              "(+ = push-in). peak/median > 1.6 inside one shot = a speed ramp or an accelerating move. "
              "Parallax = lower-third minus upper-third horizontal speed (non-zero => the camera travels: slider, dolly, arc).",
              "", "## Per second", "", "| s | shots | cuts | speed %W/s | zoom %/s | L50 | sat | dups |", "|---|---|---|---|---|---|---|---|"]
    for s in secs:
        lines.append(f"| {s['second']} | {s['shots']} | {s['cuts_in_second']} | {s['speed_pct_w']} | {s['zoom_pct']} | {s['L_p50']} | {s['sat']} | {s['dup_frames']} |")
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:4]))
    print(f"report: {out / 'REPORT.md'}")


if __name__ == "__main__":
    main()
