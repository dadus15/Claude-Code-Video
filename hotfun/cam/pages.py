"""Wykrywanie stron historii w nagraniu i uśrednianie klatek każdej strony."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import cv2
import numpy as np

from ..video import iter_samples, probe
from .align import Aligner
from .profile import Profile


@dataclass
class Page:
    t_start: float
    t_end: float
    image: np.ndarray       # uśredniony obraz płótna kanonicznego (uint8)
    valid: np.ndarray       # maska: co było w kadrze
    n_frames: int
    inliers: int


def _signature(prof: Profile, canvas_img: np.ndarray) -> np.ndarray:
    """Tani podpis strony: 135 komórek po 6x6 pikseli."""
    s = prof.cell_size
    c = prof.cell_crops(canvas_img).reshape(-1, s, s, 3)
    small = np.stack([cv2.resize(x, (6, 6), interpolation=cv2.INTER_AREA) for x in c])
    return small.reshape(len(c), -1).astype(np.float32) / 255.0


class PageExtractor:
    def __init__(self, prof: Profile):
        self.prof = prof
        self.al = Aligner(prof)
        self.H_last: np.ndarray | None = None
        self.realign_every = max(4, int(round(prof.sample_fps * 0.6)))

    def _finish(self, frames: list[tuple[float, np.ndarray]], t_end: float) -> Page | None:
        if len(frames) < self.prof.min_page_samples:
            return None
        mid = frames[len(frames) // 2][1]
        H, inl = self.al.align(mid)
        if H is None or inl < self.prof.min_inliers:
            return None
        acc = np.zeros(self.prof.canvas[::-1] + (3,), np.float32)
        for _, f in frames:
            acc += self.al.warp(f, H)
        img = (acc / len(frames)).round().astype(np.uint8)
        return Page(frames[0][0], t_end, img, self.al.valid_mask(mid.shape, H), len(frames), inl)

    def iter_pages(self, path: str, start: float = 0.0, duration: float | None = None) -> Iterator[Page]:
        info = probe(path)
        # klatki skalowane do rozdzielczości klatki wzorcowej (szybciej i spójniej przy filmach HD/4K)
        rh, rw = self.prof.reference.shape[:2]
        if (info.width, info.height) != (rw, rh):
            sw = rw if info.width <= info.height else rh * info.width // info.height
            sw -= sw % 2
            sh = int(round(info.height * sw / info.width / 2)) * 2
        else:
            sw, sh = info.width, info.height
        prev_sig = None
        run: list[tuple[float, np.ndarray]] = []
        last_t = start
        since_align = 0
        for t, frame in iter_samples(path, (0, 0, sw, sh), self.prof.sample_fps, start, duration,
                                     scale=(sw, sh) if (sw, sh) != (info.width, info.height) else None):
            frame = frame.copy()
            since_align += 1
            # okresowe odświeżenie dopasowania (kamera w ręku się przesuwa; stare dopasowanie
            # mogłoby "zamrozić" wykrywanie zmian stron)
            if self.H_last is None or since_align >= self.realign_every:
                H, inl = self.al.align(frame)
                since_align = 0
                if H is not None and inl >= self.prof.min_inliers:
                    self.H_last = H
                    if run:   # podpis poprzedniej klatki w nowym dopasowaniu (bez sztucznej "zmiany")
                        prev_sig = _signature(self.prof, self.al.warp(run[-1][1], H))
                elif self.H_last is None:
                    continue
            sig = _signature(self.prof, self.al.warp(frame, self.H_last))
            changed = prev_sig is None or float(np.median(np.abs(sig - prev_sig).mean(1))) > self.prof.change_threshold
            if changed:
                if run:
                    p = self._finish(run, last_t)
                    if p:
                        yield p
                run = []
            run.append((t, frame))
            if len(run) > 12:      # długo stojąca strona: trzymaj tylko kilka klatek
                run.pop(len(run) // 2)
            prev_sig, last_t = sig, t
        if run:
            p = self._finish(run, last_t)
            if p:
                yield p
