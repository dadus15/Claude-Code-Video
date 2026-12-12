#!/usr/bin/env python3
"""reel_fx - 9:16 commercial reel compositor with modern finishing effects.

Built for AI-generated (Seedance / Higgsfield) automotive and product shots.
One JSON EDL in, one H.264 picture master out (+ <out>.timeline.json with cue
points for the sound mix).

Effects (all optional, per shot or global):
  speed      speed curve [[u, speed], ...]; u = 0..1 across the shot's output.
             speed = source frames per output frame (1 = native, 2 = 2x fast,
             0.5 = half speed). Shutter-accurate: each output frame averages the
             source frames its virtual 180-degree shutter would have seen, so a
             speed-up carries real motion blur instead of strobing. Speeds < 1
             blend neighbour frames (soft ghost, no optical-flow warping of
             spokes) - prefer sources generated natively in slow motion.
  push       product-anchored push {"from","to","anchor":[x,y],"ease"}
  shake      impact shake at the shot start {"amp":px,"hz":,"decay":s}
  caption    one line, lower third, fades in/out
  title      {"text","sub","y","size","style":"mask"|"track_in"}
  trans_out  transition into the next segment:
               {"type":"cut"}                         hard cut (default)
               {"type":"whip","dir":"left|right|up|down","frames":8}
               {"type":"zoom","frames":8}             zoom-blur through
               {"type":"leak","frames":12}            warm light-leak dissolve
               {"type":"slide","dir":"left","frames":12}  push-slide
  finish     global: grain, halation, vignette, ca (chromatic aberration),
             contrast, saturation, letterbox (bars that animate in/out)

Card: white brand end card with CTA ("card" block); contact details may live in
a separate git-ignored JSON referenced by card.contact.

Usage: python3 reel_fx.py edl.json out.mp4
Requirements: ffmpeg, numpy, opencv-python-headless, pillow.
"""
import json
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT_DIR = HERE.parent / "assets" / "fonts"
W, H = 1080, 1920


# ---------------------------------------------------------------- helpers
def ease(name, t):
    t = min(max(float(t), 0.0), 1.0)
    if name == "out_cubic":
        return 1 - (1 - t) ** 3
    if name == "in_cubic":
        return t ** 3
    if name == "inout_cubic":
        return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
    if name == "inout_quint":
        return 16 * t ** 5 if t < 0.5 else 1 - (-2 * t + 2) ** 5 / 2
    if name == "inout_sine":
        return 0.5 - 0.5 * np.cos(np.pi * t)
    if name == "out_expo":
        return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)
    return t


def hexbgr(h):
    return tuple(int(h[i:i + 2], 16) for i in (5, 3, 1))


_font_cache = {}


def font(weight, size):
    key = (weight, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONT_DIR / f"DMSans-{weight}.ttf"), size)
    return _font_cache[key]


def text_rgba(text, weight, size, track=0.0, color=(255, 255, 255), shadow=True):
    """RGBA (RGB order) text strip with letter tracking and a soft shadow."""
    f = font(weight, size)
    adv = [f.getlength(c) for c in text]
    total = int(sum(adv) + track * size * max(len(text) - 1, 0)) + 40
    img = Image.new("RGBA", (max(total, 1), int(size * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 20
    for c, a in zip(text, adv):
        if shadow:
            d.text((x + 2, 15), c, font=f, fill=(0, 0, 0, 120))
        d.text((x, 12), c, font=f, fill=tuple(color) + (255,))
        x += a + track * size
    arr = np.array(img)
    if shadow:
        a = arr[..., 3].astype(np.float32)
        arr[..., 3] = np.maximum(a, cv2.GaussianBlur(a, (0, 0), 6) * 0.55).astype(np.uint8)
    return arr


def blit(canvas, rgba, cx, y, alpha=1.0, clip_top=None, clip_bottom=None):
    h, w = rgba.shape[:2]
    x, y = int(cx - w / 2), int(y)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if clip_top is not None:
        y0 = max(y0, int(clip_top))
    if clip_bottom is not None:
        y1 = min(y1, int(clip_bottom))
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + src[..., :3][..., ::-1] * a


def shift(img, dx, dy, border=cv2.BORDER_REFLECT):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)


def zoom(img, s, cx=W / 2, cy=H / 2):
    M = np.float32([[s, 0, cx - cx * s], [0, s, cy - cy * s]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def dir_blur(img, length, horizontal=True):
    """Directional (camera-pan) motion blur, done at quarter res for speed."""
    L = int(length)
    if L < 3:
        return img
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    k = max(3, L // 4) | 1
    ksize = (k, 1) if horizontal else (1, k)
    b = cv2.blur(small, ksize)
    b = cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR)
    # keep some full-res detail at low blur lengths
    mix = min(1.0, L / 60.0)
    return img * (1 - mix) + b * mix


def zoom_blur(img, strength, samples=6):
    """Radial zoom blur: average of copies scaled around the centre."""
    if strength < 0.005:
        return img
    acc = np.zeros_like(img)
    for i in range(samples):
        acc += zoom(img, 1.0 + strength * i / (samples - 1))
    return acc / samples


# ---------------------------------------------------------------- source
class ClipReader:
    """Sequential reader with a small cache; indices must be (mostly) increasing."""

    def __init__(self, path, keep=12):
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise SystemExit(f"cannot open {path}")
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.next = 0
        self.cache = OrderedDict()
        self.keep = keep

    def get(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i in self.cache:
            return self.cache[i]
        if i < self.next:  # rewind (rare)
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            self.next = i
        f = None
        while self.next <= i:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.cache[self.next] = fr.astype(np.float32)
            while len(self.cache) > self.keep:
                self.cache.popitem(last=False)
            f = self.cache[self.next]
            self.next += 1
        if f is None:  # past the end: hold last frame
            return self.cache[next(reversed(self.cache))]
        return self.cache[i]


def speed_at(curve, u):
    return float(np.interp(u, [k[0] for k in curve], [k[1] for k in curve]))


def place(frame, z=1.0, anchor=(0.5, 0.5)):
    sh, sw = frame.shape[:2]
    base = max(W / sw, H / sh)
    s = base * z
    ax, ay = anchor[0] * sw, anchor[1] * sh
    sx, sy = ax * base + (W - sw * base) / 2, ay * base + (H - sh * base) / 2
    M = np.float32([[s, 0, sx - ax * s], [0, s, sy - ay * s]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- segments
class Shot:
    def __init__(self, cfg, root, fps):
        self.cfg, self.fps = cfg, fps
        self.reader = ClipReader(root / cfg["src"])
        self.n = int(round(cfg["dur"] * fps))
        curve = cfg.get("speed", [[0, 1.0], [1, 1.0]])
        pos, self.pos, self.spd = cfg.get("src_in", 0.0) * fps, [], []
        for k in range(self.n):
            s = speed_at(curve, k / max(self.n - 1, 1))
            self.pos.append(pos)
            self.spd.append(s)
            pos += s
        self.shutter = cfg.get("shutter", 180) / 360.0
        self.txt = {}
        self.grade = self._fit_grade(cfg.get("grade"))

    def _fit_grade(self, g):
        """Per-shot grade. {"gamma":0.9,"sat":1.1,"gain":1.0} applied as is, or
        {"match_L50":40,"match_sat":0.29} solved from 5 sample frames so that the median
        L* (0-100) and mean HSV saturation hit the reference values measured by
        analyze_reference.py. Applied before the global finish."""
        if not g:
            return None
        g = dict(g)
        if "match_L50" in g or "match_sat" in g:
            ks = np.linspace(0, self.n - 1, 5).astype(int)
            smp = [np.clip(place(self.source(k), 1.0, [0.5, 0.5]), 0, 255)[::4, ::4] / 255.0 for k in ks]

            def meas(gamma, sat):
                Ls, Ss = [], []
                for x in smp:
                    y = np.clip(x, 0, 1) ** gamma
                    m = y.mean(axis=2, keepdims=True)
                    y = np.clip(m + (y - m) * sat, 0, 1).astype(np.float32)
                    Ls.append(np.median(cv2.cvtColor(y, cv2.COLOR_BGR2LAB)[..., 0]))
                    Ss.append(cv2.cvtColor(y, cv2.COLOR_BGR2HSV)[..., 1].mean())
                return float(np.mean(Ls)), float(np.mean(Ss))

            gamma, sat = 1.0, 1.0
            for _ in range(4):  # alternate: gamma for L50, then sat for saturation
                if "match_L50" in g:
                    lo, hi = 0.35, 2.5
                    for _ in range(18):
                        mid = (lo + hi) / 2
                        if meas(mid, sat)[0] > g["match_L50"]:
                            lo = mid
                        else:
                            hi = mid
                    gamma = (lo + hi) / 2
                if "match_sat" in g:
                    s_now = meas(gamma, 1.0)[1]
                    sat = float(np.clip(g["match_sat"] / max(s_now, 1e-3), 0.5, 1.6))
            g["gamma"], g["sat"] = gamma, sat
            L, S = meas(gamma, sat)
            print(f"  grade {self.cfg.get('name', '')}: gamma {gamma:.3f} sat x{sat:.2f} -> L50 {L:.1f} sat {S:.3f}")
        return g

    def apply_grade(self, img):
        g = self.grade
        if not g:
            return img
        x = np.clip(img / 255.0, 0, 1) ** g.get("gamma", 1.0) * g.get("gain", 1.0)
        if g.get("sat", 1.0) != 1.0:
            m = x.mean(axis=2, keepdims=True)
            x = m + (x - m) * g["sat"]
        return np.clip(x, 0, 1) * 255.0

    def source(self, k):
        p, s = self.pos[k], self.spd[k]
        span = s * self.shutter  # source frames the virtual shutter is open for
        if s >= 1.0:
            n = max(1, int(round(span)) + (1 if span > 1.0 else 0))
            idx = [int(round(p + j * span / max(n - 1, 1))) for j in range(n)] if n > 1 else [int(round(p))]
            acc = sum(self.reader.get(i) for i in idx)
            return acc / len(idx)
        # slow-down: blend the two neighbours by fraction (no warping)
        i0 = int(np.floor(p))
        a = p - i0
        f0 = self.reader.get(i0)
        if a < 0.08:
            return f0
        return f0 * (1 - a) + self.reader.get(i0 + 1) * a

    def render(self, k):
        cfg = self.cfg
        u = k / max(self.n - 1, 1)
        p = cfg.get("push", {"from": 1.0, "to": 1.0, "anchor": [0.5, 0.5]})
        z = p["from"] + (p["to"] - p["from"]) * ease(p.get("ease", "inout_sine"), u)
        img = self.apply_grade(place(self.source(k), z, p.get("anchor", [0.5, 0.5])))
        t = k / self.fps
        sh = cfg.get("shake")
        if sh:
            env = np.exp(-t / sh.get("decay", 0.14))
            if env > 0.02:
                amp = sh.get("amp", 14) * env
                hz = sh.get("hz", 13)
                img = shift(zoom(img, 1.0 + 0.025 * env), amp * 0.35 * np.sin(2 * np.pi * hz * t + 1.3),
                            amp * np.sin(2 * np.pi * hz * t))
        self.overlays(img, t)
        return img

    def overlays(self, img, t):
        cfg, dur = self.cfg, self.cfg["dur"]
        cap = cfg.get("caption")
        if cap:
            if cap not in self.txt:
                self.txt[cap] = text_rgba(cap, 700, cfg.get("caption_size", 50), 0.01)
            a_in = ease("out_cubic", (t - 0.15) / 0.4)
            a_out = 1 - ease("in_cubic", (t - (dur - 0.4)) / 0.35)
            a = max(0.0, min(a_in, a_out))
            blit(img, self.txt[cap], W / 2, cfg.get("caption_y", 1330) + (1 - a_in) * 18, a)
        title = cfg.get("title")
        if not title:
            return
        y, at = title.get("y", 260), title.get("at", 0.3)
        size, style = title.get("size", 96), title.get("style", "mask")
        accent = hexbgr(title.get("accent", "#0AF0F0"))
        if style == "track_in":
            # letters arrive wide and soft, settle tight and sharp (current title standard)
            k1 = ease("out_expo", (t - at) / 1.1)
            if k1 <= 0:
                return
            track = 0.12 + 0.9 * (1 - k1)
            key = ("TI", round(track, 2))
            if key not in self.txt:
                self.txt[key] = text_rgba(title["text"], 700, size, track)
            rg = self.txt[key].copy()
            blur = 10 * (1 - k1)
            if blur > 0.6:
                rg[..., 3] = cv2.GaussianBlur(rg[..., 3], (0, 0), blur)
            blit(img, rg, W / 2, y, min(1.0, k1 * 1.6))
            rh = rg.shape[0]
        else:  # masked rise
            key = ("T", title["text"])
            if key not in self.txt:
                self.txt[key] = text_rgba(title["text"], 700, size, 0.12)
            rg = self.txt[key]
            rh = rg.shape[0]
            k1 = ease("out_cubic", (t - at) / 0.72)
            if k1 <= 0:
                return
            blit(img, rg, W / 2, y + (1 - k1) * rh, 1.0, clip_top=y, clip_bottom=y + rh)
        half = int(36 * ease("out_cubic", (t - at - 0.2) / 0.6))
        if half > 0:
            img[y + rh + 6:y + rh + 9, W // 2 - half:W // 2 + half] = accent
        if title.get("sub"):
            key = ("S", title["sub"])
            if key not in self.txt:
                self.txt[key] = text_rgba(title["sub"], 500, 36, 0.22)
            k2 = ease("out_cubic", (t - at - 0.35) / 0.6)
            blit(img, self.txt[key], W / 2, y + rh + 24 + (1 - k2) * 20, k2)


class Card:
    def __init__(self, cfg, fps):
        self.cfg, self.fps = cfg, fps
        self.n = int(round(cfg["dur"] * fps))
        self.txt = {}

    def t_rgba(self, text, wgt, size, tr, col):
        key = (text, wgt, size, tr, col)
        if key not in self.txt:
            self.txt[key] = text_rgba(text, wgt, size, tr, col, shadow=False)
        return self.txt[key]

    def render(self, k):
        cfg, t = self.cfg, k / self.fps
        c = np.full((H, W, 3), 255, np.float32)
        navy = tuple(int(cfg["navy"][i:i + 2], 16) for i in (1, 3, 5))
        red = tuple(int(cfg["red"][i:i + 2], 16) for i in (1, 3, 5))
        logo = cfg.get("logo")
        items = [] if logo else [(cfg["brand"], 700, 92, 0.16, navy, 640, 0.10)]
        items += [
            ("UNLOCK YOUR ", 700, 54, 0.16, navy, 800, 0.35),
            ("CUSTOM FORGED WHEELS", 500, 34, 0.22, navy, 1120, 0.65),
            (cfg.get("phone", ""), 700, 58, 0.04, navy, 1230, 0.80),
            (cfg.get("email", ""), 500, 34, 0.0, navy, 1330, 0.90),
        ]
        if logo:
            if "logo" not in self.txt:
                lg = cv2.imread(str(logo), cv2.IMREAD_UNCHANGED)
                s = cfg.get("logo_w", 620) / lg.shape[1]
                lg = cv2.resize(lg, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
                if lg.shape[2] == 3:
                    lg = np.dstack([lg, np.full(lg.shape[:2], 255, np.uint8)])
                self.txt["logo"] = lg[..., [2, 1, 0, 3]]
            k0 = ease("out_cubic", (t - 0.1) / 0.7)
            lg = self.txt["logo"]
            blit(c, lg, W / 2, 700 - lg.shape[0] + (1 - k0) * 50, k0)
        for text, wgt, size, tr, col, y, delay in items:
            if not text:
                continue
            k = ease("out_cubic", (t - delay) / 0.7)
            if k <= 0:
                continue
            rgba = self.t_rgba(text, wgt, size, tr, col)
            if text == "UNLOCK YOUR ":
                style = self.t_rgba("STYLE", wgt, size, tr, red)
                total = rgba.shape[1] + style.shape[1] - 40
                cx0 = W / 2 - total / 2 + rgba.shape[1] / 2
                cx1 = cx0 + rgba.shape[1] / 2 + style.shape[1] / 2 - 40
                blit(c, rgba, cx0, y + (1 - k) * 60, 1.0, clip_top=y, clip_bottom=y + rgba.shape[0])
                k2 = ease("out_cubic", (t - delay - 0.27) / 0.7)
                if k2 > 0:
                    blit(c, style, cx1, y + (1 - k2) * 60, 1.0, clip_top=y, clip_bottom=y + style.shape[0])
                continue
            blit(c, rgba, W / 2, y + (1 - k) * 60, min(1.0, k * 1.4), clip_top=y, clip_bottom=y + rgba.shape[0])
        k = ease("out_cubic", (t - 0.55) / 0.6)
        if k > 0:
            half = int(48 * k)
            c[905:909, W // 2 - half:W // 2 + half] = np.array(red[::-1], np.float32)
        # one slow light sweep across the card
        sw = (t - 1.2) / 1.0
        if 0 < sw < 1:
            xs = np.arange(W, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None] * 0.35
            centre = -700 + sw * (W + 1400)
            band = np.exp(-((xs - centre) / 90.0) ** 2)[..., None]
            c = c * (1 - 0.06 * band)
        return c


# ---------------------------------------------------------------- transitions
def transition(kind, a, b, t, cfg):
    """a, b: float32 frames of the outgoing / incoming segment; t in (0,1)."""
    if kind == "whip":
        d = cfg.get("dir", "left")
        e = ease("inout_quint", t)
        v = 4 * t * (1 - t)  # velocity envelope, peaks mid-way
        horiz = d in ("left", "right")
        span = W if horiz else H
        sgn = -1 if d in ("left", "up") else 1
        off = sgn * e * span
        if horiz:
            fa, fb = shift(a, off, 0), shift(b, off - sgn * span, 0)
        else:
            fa, fb = shift(a, 0, off), shift(b, 0, off - sgn * span)
        # the frames are pasted edge to edge, as one long pan
        m = np.zeros((H, W, 1), np.float32)
        if horiz:
            bx = int(np.clip(W + off if sgn < 0 else off, 0, W))
            if sgn < 0:
                m[:, bx:] = 1
            else:
                m[:, :bx] = 1
        else:
            by = int(np.clip(H + off if sgn < 0 else off, 0, H))
            if sgn < 0:
                m[by:] = 1
            else:
                m[:by] = 1
        img = fa * (1 - m) + fb * m
        return dir_blur(img, v * cfg.get("blur", 260), horiz)
    if kind == "zoom":
        if t < 0.5:
            s = ease("in_cubic", t / 0.5)
            img = zoom_blur(zoom(a, 1 + 0.5 * s), 0.25 * s)
        else:
            s = 1 - ease("out_cubic", (t - 0.5) / 0.5)
            img = zoom_blur(zoom(b, 1 + 0.35 * s), 0.25 * s)
        return img
    if kind == "leak":
        e = ease("inout_sine", t)
        img = a * (1 - e) + b * e
        peak = np.sin(np.pi * t)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = W * (-0.2 + 1.4 * t)
        blob = np.exp(-(((xx - cx) / (W * 0.55)) ** 2 + ((yy - H * 0.35) / (H * 0.6)) ** 2))[..., None]
        warm = np.array([0.25, 0.55, 1.0], np.float32)  # BGR orange, screen-blended
        return img + (255.0 - img) * blob * warm * cfg.get("strength", 0.38) * peak
    if kind == "slide":
        d = cfg.get("dir", "left")
        e = ease("inout_cubic", t)
        sgn = -1 if d == "left" else 1
        off = int(sgn * e * W)
        out = np.empty_like(a)
        if sgn < 0:
            o = -off
            out[:, :W - o] = a[:, o:]
            out[:, W - o:] = b[:, :o]
        else:
            o = off
            out[:, o:] = a[:, :W - o]
            out[:, :o] = b[:, W - o:]
        return out
    return b if t >= 0.5 else a


# ---------------------------------------------------------------- finishing
class Finish:
    def __init__(self, cfg, seed=7):
        self.cfg = cfg or {}
        self.rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / np.sqrt(2)
        v = self.cfg.get("vignette", 0.0)
        self.vig = (1 - v * np.clip(r, 0, 1) ** 2.2)[..., None].astype(np.float32)

    def apply(self, img, t_total, t):
        c = self.cfg
        x = img / 255.0
        if c.get("contrast", 1.0) != 1.0:  # S-curve around mid grey
            x = 0.5 + (x - 0.5) * c["contrast"]
        if c.get("saturation", 1.0) != 1.0:
            g = x.mean(axis=2, keepdims=True)
            x = g + (x - g) * c["saturation"]
        x = np.clip(x, 0, 1)
        if c.get("halation", 0) > 0:  # red-orange glow bleeding from highlights
            lum = x.max(axis=2)
            hi = np.clip((lum - 0.78) / 0.22, 0, 1)
            small = cv2.resize(hi, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (W, H))[..., None]
            x = x + glow * np.array([0.10, 0.28, 0.85], np.float32) * c["halation"]
        if c.get("ca", 0) > 0:  # lateral chromatic aberration toward the edges
            s = c["ca"] / 1000.0
            red = np.float32([[1 + s, 0, -W / 2 * s], [0, 1 + s, -H / 2 * s]])
            blue = np.float32([[1 - s, 0, W / 2 * s], [0, 1 - s, H / 2 * s]])
            x[..., 2] = cv2.warpAffine(np.ascontiguousarray(x[..., 2]), red, (W, H), borderMode=cv2.BORDER_REFLECT)
            x[..., 0] = cv2.warpAffine(np.ascontiguousarray(x[..., 0]), blue, (W, H), borderMode=cv2.BORDER_REFLECT)
        if c.get("vignette", 0) > 0:
            x = x * self.vig
        if c.get("grain", 0) > 0:  # organic grain, strongest in the mid-tones
            g = self.rng.standard_normal((H // 2, W // 2)).astype(np.float32)
            g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
            lum = x.mean(axis=2, keepdims=True)
            x = x + g[..., None] * c["grain"] * (0.35 + 2.6 * lum * (1 - lum))
        lb = c.get("letterbox")
        if lb:  # animated cinema bars: {"ratio":1.0, "in":[t0,t1], "out":[t0,t1]}
            full = (H - W / lb.get("ratio", 1.0)) / 2
            k = ease("inout_cubic", (t_total - lb["in"][0]) / max(lb["in"][1] - lb["in"][0], 1e-3))
            if "out" in lb:
                k = min(k, 1 - ease("inout_cubic", (t_total - lb["out"][0]) / max(lb["out"][1] - lb["out"][0], 1e-3)))
            bar = int(full * k)
            if bar > 0:
                x[:bar] = 0
                x[H - bar:] = 0
        return np.clip(x * 255.0, 0, 255)


# ---------------------------------------------------------------- main
def main():
    edl_path = Path(sys.argv[1])
    out = sys.argv[2]
    edl = json.load(open(edl_path))
    fps = edl["fps"]
    root = edl_path.parent
    segs = [Shot(s, root, fps) for s in edl["shots"]]
    if "card" in edl:
        card = dict(edl["card"])
        if "contact" in card:
            card.update(json.load(open(root / card["contact"])))
        if card.get("logo"):
            card["logo"] = str(root / card["logo"])
        segs.append(Card(card, fps))
    trans = [s.get("trans_out", {"type": "cut"}) for s in edl["shots"]] + [{"type": "cut"}]
    fin = Finish(edl.get("finish"))
    starts, T = [], 0
    for s in segs:
        starts.append(T)
        T += s.n
    ff = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(edl.get("crf", 18)),
         "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    timeline = []
    for si, s in enumerate(segs):
        name = s.cfg.get("name", "end_card") if isinstance(s, Shot) else "end_card"
        timeline.append({"name": name, "start": round(starts[si] / fps, 3), "dur": round(s.n / fps, 3),
                         "trans_out": trans[si]["type"]})
    for g in range(T):
        si = max(i for i, st in enumerate(starts) if st <= g)
        s, k = segs[si], g - starts[si]
        img = None
        # outgoing half of a transition at the end of this segment
        tr = trans[si]
        f = tr.get("frames", 0) if tr["type"] != "cut" else 0
        if f and si + 1 < len(segs) and k >= s.n - f // 2:
            j = k - (s.n - f // 2)
            img = transition(tr["type"], s.render(k), segs[si + 1].render(0), (j + 0.5) / f, tr)
        # incoming half of the previous segment's transition
        if img is None and si > 0:
            tp = trans[si - 1]
            fp = tp.get("frames", 0) if tp["type"] != "cut" else 0
            if fp and k < fp - fp // 2:
                prev = segs[si - 1]
                j = fp // 2 + k
                img = transition(tp["type"], prev.render(prev.n - 1), s.render(k), (j + 0.5) / fp, tp)
        if img is None:
            img = s.render(k)
        if isinstance(s, Card) and not (edl.get("finish") or {}).get("finish_card", False):
            out_img = np.clip(img, 0, 255)
        else:
            out_img = fin.apply(img, g / fps, k / fps)
        ff.stdin.write(out_img.astype(np.uint8).tobytes())
    ff.stdin.close()
    ff.wait()
    json.dump({"fps": fps, "duration": round(T / fps, 3), "segments": timeline},
              open(out + ".timeline.json", "w"), indent=2)
    print(f"wrote {out}  {T / fps:.2f}s  ({T} frames)")


if __name__ == "__main__":
    main()
