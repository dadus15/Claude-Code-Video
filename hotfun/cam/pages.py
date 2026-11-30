"""Wykrywanie stron historii w nagraniu i uśrednianie klatek każdej strony."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import cv2
import numpy as np

from ..video import iter_samples, probe
from .align import Aligner, Tracker
from .profile import Profile


@dataclass
class Page:
    t_start: float
    t_end: float
    image: np.ndarray       # uśredniony obraz płótna kanonicznego (uint8)
    valid: np.ndarray       # maska: co było w kadrze
    n_frames: int
    inliers: int


SIG_SCALE = 0.5   # podpis strony liczony na płótnie w połowie rozdzielczości (4x mniej pikseli)


def _signature(prof: Profile, small_canvas: np.ndarray) -> np.ndarray:
    """Tani podpis strony: 135 komórek po 6x6 pikseli (z płótna w skali SIG_SCALE)."""
    h = int(prof.cell_size * SIG_SCALE) // 2
    out = np.empty((135, 6 * 6 * 3), np.float32)
    for k, (x, y) in enumerate(prof.cells.reshape(-1, 2) * SIG_SCALE):
        x0, y0 = int(round(x)) - h, int(round(y)) - h
        out[k] = cv2.resize(small_canvas[y0:y0 + 2 * h, x0:x0 + 2 * h], (6, 6), interpolation=cv2.INTER_AREA).reshape(-1)
    return out * (1.0 / 255.0)


class PageExtractor:
    MAX_AVG_FRAMES = 6   # ile klatek strony uśredniać

    def __init__(self, prof: Profile, aligner: Aligner | None = None):
        self.prof = prof
        self.al = aligner or Aligner(prof)
        self.tr = Tracker(self.al)
        S = np.diag([SIG_SCALE, SIG_SCALE, 1.0])
        self.S = S
        self.small = (int(prof.canvas[0] * SIG_SCALE), int(prof.canvas[1] * SIG_SCALE))
        self.n_sift = 0
        self.decoder_threads = 0   # 0 = ffmpeg sam dobiera; w procesach równoległych 1
        self.sift_every_pages = int(prof.raw.get("sift_every_pages", 1))
        self.n_samples = 0          # przeanalizowane klatki
        self.n_noscreen = 0         # klatki, w których nie znaleziono ekranu automatu
        self.on_sample = None       # wywoływane po każdej klatce: on_sample(t)
        self.pages_since_sift = 10 ** 6

    def _finish(self, run: list, t_end: float, cur: tuple | None) -> Page | None:
        """Kończy stronę: precyzyjny SIFT dla środkowej klatki, pozostałe klatki przez względny
        ruch ze śledzenia, uśrednienie. `cur` = (szara klatka, H śledzenia) bieżącej klatki
        — tracker dostaje z niej nową, precyzyjną kotwicę."""
        if len(run) < self.prof.min_page_samples:
            return None
        _, mid, mid_gray, H_mid_tr = run[len(run) // 2]
        self.pages_since_sift += 1
        if self.pages_since_sift < self.sift_every_pages and self.tr.inliers >= 3 * self.prof.min_inliers:
            # śledzenie jest pewne: jego homografia wystarcza (kotwica SIFT była niedawno)
            H, inl = H_mid_tr, self.tr.inliers
            corr = np.eye(3)
            idx = np.unique(np.linspace(0, len(run) - 1, min(len(run), self.MAX_AVG_FRAMES)).round().astype(int))
            acc = np.zeros(self.prof.canvas[::-1] + (3,), np.float32)
            for i in idx:
                _, f, _, Ht = run[i]
                acc += self.al.warp(f, Ht)
            img = (acc / len(idx)).round().astype(np.uint8)
            return Page(run[0][0], t_end, img, self.al.valid_mask(mid.shape, H), len(run), inl)
        self.pages_since_sift = 0
        H, inl = self.al.align(mid, H_mid_tr, mid_gray)
        self.n_sift += 1
        if H is None or inl < self.prof.min_inliers:
            H, inl = self.al.align(mid, None, mid_gray)
            self.n_sift += 1
        if H is None or inl < self.prof.min_inliers:
            return None
        corr = H @ np.linalg.inv(H_mid_tr)        # poprawka: śledzenie -> precyzyjne dopasowanie
        idx = np.unique(np.linspace(0, len(run) - 1, min(len(run), self.MAX_AVG_FRAMES)).round().astype(int))
        acc = np.zeros(self.prof.canvas[::-1] + (3,), np.float32)
        for i in idx:
            _, f, _, Ht = run[i]
            acc += self.al.warp(f, corr @ Ht)
        img = (acc / len(idx)).round().astype(np.uint8)
        if cur is not None:
            g, Hc = cur
            self.tr.set_anchor(corr @ Hc, inl, g)
        return Page(run[0][0], t_end, img, self.al.valid_mask(mid.shape, H), len(run), inl)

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
        run: list = []
        last_t = start
        for t, frame in iter_samples(path, (0, 0, sw, sh), self.prof.sample_fps, start, duration,
                                     scale=(sw, sh) if (sw, sh) != (info.width, info.height) else None,
                                     threads=self.decoder_threads):
            frame = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            H = self.tr.update(frame, gray)
            self.n_samples += 1
            if H is None:
                self.n_noscreen += 1
                if self.on_sample:
                    self.on_sample(t)
                continue
            if self.on_sample:
                self.on_sample(t)
            H = H.copy()
            sig = _signature(self.prof, cv2.warpPerspective(frame, self.S @ H, self.small, flags=cv2.INTER_LINEAR))
            changed = prev_sig is None or float(np.median(np.abs(sig - prev_sig).mean(1))) > self.prof.change_threshold
            if changed and run:
                p = self._finish(run, last_t, (gray, H))
                if p:
                    yield p
                run = []
            run.append((t, frame, gray, H))
            if len(run) > 12:      # długo stojąca strona: trzymaj tylko kilka klatek
                run.pop(len(run) // 2)
            prev_sig, last_t = sig, t
        if run:
            p = self._finish(run, last_t, None)
            if p:
                yield p
