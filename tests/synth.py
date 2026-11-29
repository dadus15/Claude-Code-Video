"""Generator syntetycznego nagrania "Hot Fun": 9 układów 3x3, każdy 5x3 figur.

Służy wyłącznie testom: daje wideo z dokładnie znanymi momentami zatrzymania
bębnów i znanym układem figur (ground truth).
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field

import cv2
import numpy as np

FRAME_W, FRAME_H = 960, 540
LAYOUT_W, LAYOUT_H = 260, 150
GAP_X, GAP_Y = 20, 15
GRID_X, GRID_Y = 70, 30
N_SYMBOLS = 8


def layout_boxes() -> list[tuple[int, int, int, int]]:
    boxes = []
    for r in range(3):
        for c in range(3):
            boxes.append((GRID_X + c * (LAYOUT_W + GAP_X), GRID_Y + r * (LAYOUT_H + GAP_Y), LAYOUT_W, LAYOUT_H))
    return boxes


def draw_symbol(img: np.ndarray, sym: int, x: int, y: int, w: int, h: int) -> None:
    """Rysuje figurę `sym` w prostokącie (x, y, w, h)."""
    cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), (30, 25, 20), -1)
    cx, cy = x + w // 2, y + h // 2
    r = min(w, h) // 2 - 6
    if sym == 0:
        cv2.circle(img, (cx, cy), r, (40, 40, 230), -1)
    elif sym == 1:
        cv2.rectangle(img, (cx - r, cy - r), (cx + r, cy + r), (40, 200, 40), -1)
    elif sym == 2:
        pts = np.array([[cx, cy - r], [cx - r, cy + r], [cx + r, cy + r]], np.int32)
        cv2.fillPoly(img, [pts], (230, 120, 30))
    elif sym == 3:
        cv2.putText(img, "7", (cx - r // 2 - 2, cy + r - 2), cv2.FONT_HERSHEY_SIMPLEX, r / 13, (0, 220, 255), 3)
    elif sym == 4:
        pts = np.array([[cx, cy - r], [cx - r, cy], [cx, cy + r], [cx + r, cy]], np.int32)
        cv2.fillPoly(img, [pts], (200, 40, 200))
    elif sym == 5:
        cv2.circle(img, (cx, cy), r, (0, 140, 255), 5)
    elif sym == 6:
        cv2.line(img, (cx - r, cy - r), (cx + r, cy + r), (220, 220, 40), 6)
        cv2.line(img, (cx - r, cy + r), (cx + r, cy - r), (220, 220, 40), 6)
    elif sym == 7:
        cv2.putText(img, "$", (cx - r // 2 - 2, cy + r - 2), cv2.FONT_HERSHEY_SIMPLEX, r / 13, (240, 240, 240), 3)
    else:
        raise ValueError(sym)


def render_layout(img: np.ndarray, box, codes) -> None:
    x, y, w, h = box
    cw, ch = w // 5, h // 3
    for i, sym in enumerate(codes):
        r, c = divmod(i, 5)
        draw_symbol(img, int(sym), x + c * cw, y + r * ch, cw, ch)


def render_scene(scene_codes: np.ndarray) -> np.ndarray:
    """scene_codes: (9, 15) -> pełna klatka BGR."""
    img = np.full((FRAME_H, FRAME_W, 3), (60, 10, 90), np.uint8)
    cv2.putText(img, "HOT FUN (synthetic)", (20, FRAME_H - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    for box, codes in zip(layout_boxes(), scene_codes):
        render_layout(img, box, codes)
    return img


def render_spin(rng: np.random.Generator, phase: float) -> np.ndarray:
    """Klatka w trakcie kręcenia: losowe figury przesunięte w pionie i rozmyte."""
    img = render_scene(rng.integers(0, N_SYMBOLS, size=(9, 15)))
    shift = int(phase * 50) % 50
    img = np.roll(img, shift, axis=0)
    return cv2.blur(img, (1, 25))


@dataclass
class SynthVideo:
    path: str
    fps: float
    stops: list[tuple[float, float]] = field(default_factory=list)  # (t_start, t_end) sekundy
    scenes: list[np.ndarray] = field(default_factory=list)  # (9, 15) na każdy stop


def make_video(path: str, n_stops: int = 6, fps: float = 25.0, spin_s: float = 1.0, stop_s: float = 1.6,
               seed: int = 0, planted: dict[int, tuple[int, np.ndarray]] | None = None,
               crf: int = 28) -> SynthVideo:
    """Tworzy plik mp4 (H.264). `planted`: {nr_stopu: (nr_układu, kody(15))}."""
    rng = np.random.default_rng(seed)
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{FRAME_W}x{FRAME_H}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
         "-pix_fmt", "yuv420p", path],
        stdin=subprocess.PIPE)
    out = SynthVideo(path=path, fps=fps)
    frame_idx = 0
    n_spin, n_stop = int(round(spin_s * fps)), int(round(stop_s * fps))
    for s in range(n_stops):
        for k in range(n_spin):
            proc.stdin.write(render_spin(rng, k / n_spin).tobytes())
            frame_idx += 1
        scene = rng.integers(0, N_SYMBOLS, size=(9, 15))
        if planted and s in planted:
            li, codes = planted[s]
            scene[li] = np.asarray(codes)
        frame = render_scene(scene).tobytes()
        t0 = frame_idx / fps
        for _ in range(n_stop):
            proc.stdin.write(frame)
            frame_idx += 1
        out.stops.append((t0, (frame_idx - 1) / fps))
        out.scenes.append(scene)
    # końcowy spin, żeby ostatni stop się "zamknął"
    for k in range(n_spin):
        proc.stdin.write(render_spin(rng, k / n_spin).tobytes())
    proc.stdin.close()
    assert proc.wait() == 0
    return out
