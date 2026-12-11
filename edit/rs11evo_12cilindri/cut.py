#!/usr/bin/env python3
"""Turismo RS11 EVO x Ferrari 12Cilindri - 9:16 preview/master compositor.

Multi-clip, native 9:16 sources (Seedance). Per shot: source window, speed curve
(ramps are speed-ups only, done by picking film frames - no interpolation, so
spokes never warp), optional product-anchored push, captions and a masked title.
Ends on a white brand card with CTA.

Usage: python3 cut.py edl.json out.mp4
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path("/root/.claude/plugins/synced/5628d1e2-09fa-4684-99d7-f6f5adccad20_383ed38f-cdf3-40a8-92c9-21fa68bbbc10/youtube-edit/skills/youtube-edit/assets/fonts")
W, H = 1080, 1920


def ease(name, t):
    t = min(max(t, 0.0), 1.0)
    if name == "out_cubic":
        return 1 - (1 - t) ** 3
    if name == "in_cubic":
        return t ** 3
    if name == "inout_cubic":
        return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
    if name == "inout_sine":
        return 0.5 - 0.5 * np.cos(np.pi * t)
    return t


def font(weight, size):
    return ImageFont.truetype(str(FONT_DIR / f"DMSans-{weight}.ttf"), size)


def text_rgba(text, weight, size, track=0.0, color=(255, 255, 255), shadow=True):
    f = font(weight, size)
    widths = [f.getbbox(c)[2] - f.getbbox(c)[0] if c != " " else size * 0.28 for c in text]
    adv = [f.getlength(c) for c in text]
    total = int(sum(adv) + track * size * (len(text) - 1)) + 40
    img = Image.new("RGBA", (total, int(size * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 20
    for c, a in zip(text, adv):
        if shadow:
            d.text((x + 2, 12 + 3), c, font=f, fill=(0, 0, 0, 120))
        d.text((x, 12), c, font=f, fill=color + (255,))
        x += a + track * size
    arr = np.array(img)
    if shadow:
        a = arr[..., 3].astype(np.float32)
        blur = cv2.GaussianBlur(a, (0, 0), 6) * 0.55
        arr[..., 3] = np.maximum(a, blur).astype(np.uint8)
    return arr


def blit(canvas, rgba, cx, y, alpha=1.0, clip_top=None, clip_bottom=None):
    h, w = rgba.shape[:2]
    x = int(cx - w / 2)
    y = int(y)
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if clip_top is not None:
        y0 = max(y0, int(clip_top))
    if clip_bottom is not None:
        y1 = min(y1, int(clip_bottom))
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + src[..., :3][..., ::-1] * a


def read_clip(path):
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    return frames


def speed_at(curve, u):
    """curve: list of [t_out_fraction, speed]; linear between keys."""
    ts = [k[0] for k in curve]
    ss = [k[1] for k in curve]
    return float(np.interp(u, ts, ss))


def src_positions(shot, fps):
    """Integrate the speed curve to get a source frame index per output frame."""
    n_out = int(round(shot["dur"] * fps))
    curve = shot.get("speed", [[0, 1.0], [1, 1.0]])
    pos = shot["src_in"] * fps
    out = []
    for k in range(n_out):
        out.append(pos)
        pos += speed_at(curve, k / max(n_out - 1, 1))
    return out, n_out


def place(frame, zoom=1.0, anchor=(0.5, 0.5), offset=(0.0, 0.0)):
    """Scale source to fill 1080x1920 then push in around an anchor (fractions)."""
    sh, sw = frame.shape[:2]
    base = max(W / sw, H / sh)
    s = base * zoom
    ax, ay = anchor[0] * sw, anchor[1] * sh
    # anchor stays at the same screen position it has at zoom=1
    sx, sy = ax * base + (W - sw * base) / 2, ay * base + (H - sh * base) / 2
    M = np.array([[s, 0, sx - ax * s + offset[0]], [0, s, sy - ay * s + offset[1]]], dtype=np.float32)
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


def grade(img, g):
    if not g:
        return img
    x = img.astype(np.float32) / 255.0
    x = np.power(x, 1.0 / g.get("gamma", 1.0)) * g.get("gain", 1.0)
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


def card_frame(cfg, t):
    """White brand card with tagline and CTA, elements rising out of masks."""
    c = np.full((H, W, 3), 255, np.float32)
    navy = tuple(int(cfg["navy"][i:i + 2], 16) for i in (1, 3, 5))
    red = tuple(int(cfg["red"][i:i + 2], 16) for i in (1, 3, 5))
    items = [
        (cfg["brand"], 700, 92, 0.16, navy, 640, 0.00),
        ("UNLOCK YOUR ", 700, 54, 0.16, navy, 800, 0.27),
        ("CUSTOM FORGED WHEELS", 500, 34, 0.22, navy, 1120, 0.55),
        (cfg["phone"], 700, 58, 0.04, navy, 1230, 0.70),
        (cfg["email"], 500, 34, 0.0, navy, 1330, 0.80),
    ]
    for text, wgt, size, tr, col, y, delay in items:
        k = ease("out_cubic", (t - delay) / 0.7)
        if k <= 0:
            continue
        rgba = text_rgba(text, wgt, size, tr, col, shadow=False)
        if text == "UNLOCK YOUR ":
            style = text_rgba("STYLE", wgt, size, tr, red, shadow=False)
            total = rgba.shape[1] + style.shape[1] - 40
            cx0 = W / 2 - total / 2 + rgba.shape[1] / 2
            cx1 = cx0 + rgba.shape[1] / 2 + style.shape[1] / 2 - 40
            dy = (1 - k) * 60
            blit(c, rgba, cx0, y + dy, 1.0, clip_top=y, clip_bottom=y + rgba.shape[0])
            k2 = ease("out_cubic", (t - delay - 0.27) / 0.7)
            if k2 > 0:
                blit(c, style, cx1, y + (1 - k2) * 60, 1.0, clip_top=y, clip_bottom=y + style.shape[0])
            continue
        dy = (1 - k) * 60
        blit(c, rgba, W / 2, y + dy, min(1.0, k * 1.4), clip_top=y, clip_bottom=y + rgba.shape[0])
    # red rule
    k = ease("out_cubic", (t - 0.45) / 0.6)
    if k > 0:
        half = int(48 * k)
        c[905:909, W // 2 - half:W // 2 + half] = np.array(red[::-1], np.float32)
    return c


def main():
    edl = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    fps = edl["fps"]
    root = Path(sys.argv[1]).parent
    card = edl.get("card", {})
    if "contact" in card:  # phone/email live in a local, git-ignored file
        card.update(json.load(open(root / card["contact"])))
    ff = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(edl.get("crf", 18)),
         "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    T = 0.0
    caption_cache = {}
    timeline = []
    for shot in edl["shots"]:
        frames = read_clip(root / shot["src"])
        pos, n = src_positions(shot, fps)
        timeline.append({"name": shot["name"], "start": round(T, 3), "dur": shot["dur"]})
        for k in range(n):
            u = k / max(n - 1, 1)
            i = min(int(round(pos[k])), len(frames) - 1)
            p = shot.get("push", {"from": 1.0, "to": 1.0, "anchor": [0.5, 0.5]})
            z = p["from"] + (p["to"] - p["from"]) * ease(p.get("ease", "inout_sine"), u)
            img = place(frames[i], z, p["anchor"]).astype(np.float32)
            img = grade(img.astype(np.uint8), shot.get("grade")).astype(np.float32)
            tl = k / fps
            # caption (one line, lower third, above the TikTok UI zone)
            cap = shot.get("caption")
            if cap:
                if cap not in caption_cache:
                    caption_cache[cap] = text_rgba(cap, 700, 50, 0.01)
                a_in = ease("out_cubic", (tl - 0.15) / 0.4)
                a_out = 1 - ease("in_cubic", (tl - (shot["dur"] - 0.35)) / 0.35)
                a = max(0.0, min(a_in, a_out))
                if a > 0:
                    blit(img, caption_cache[cap], W / 2, 1330 + (1 - a_in) * 18, a)
            title = shot.get("title")
            if title:
                key = ("T", title["text"])
                if key not in caption_cache:
                    caption_cache[key] = text_rgba(title["text"], 700, title.get("size", 78), 0.12)
                    caption_cache[("S", title["text"])] = text_rgba(title.get("sub", ""), 500, 36, 0.22)
                y = title.get("y", 260)
                k1 = ease("out_cubic", (tl - title.get("at", 0.3)) / 0.72)
                if k1 > 0:
                    rg = caption_cache[key]
                    blit(img, rg, W / 2, y + (1 - k1) * rg.shape[0], 1.0, clip_top=y, clip_bottom=y + rg.shape[0])
                    half = int(36 * k1)
                    img[y + rg.shape[0] + 6:y + rg.shape[0] + 9, W // 2 - half:W // 2 + half] = (240, 240, 10)
                    k2 = ease("out_cubic", (tl - title.get("at", 0.3) - 0.3) / 0.6)
                    if k2 > 0 and title.get("sub"):
                        blit(img, caption_cache[("S", title["text"])], W / 2, y + rg.shape[0] + 24 + (1 - k2) * 20, k2)
            ff.stdin.write(np.clip(img, 0, 255).astype(np.uint8).tobytes())
        T += n / fps
    # end card, entered by a push-slide from the right over 0.5 s
    card = edl["card"]
    last = place(frames[min(int(round(pos[-1])), len(frames) - 1)], 1.0).astype(np.float32)
    n_card = int(round(card["dur"] * fps))
    timeline.append({"name": "end_card", "start": round(T, 3), "dur": card["dur"]})
    for k in range(n_card):
        t = k / fps
        c = card_frame(card, t)
        s = ease("inout_cubic", t / 0.5)
        if s < 1:
            off = int(W * s)
            frame = last.copy()
            if off > 0:
                frame[:, :W - off] = last[:, off:]
                frame[:, W - off:] = c[:, :off]
            c = frame
        ff.stdin.write(np.clip(c, 0, 255).astype(np.uint8).tobytes())
    T += n_card / fps
    ff.stdin.close()
    ff.wait()
    json.dump({"fps": fps, "duration": round(T, 3), "shots": timeline}, open(out + ".timeline.json", "w"), indent=2)
    print(f"wrote {out}  {T:.2f}s")


if __name__ == "__main__":
    main()
