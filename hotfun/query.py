"""Zamiana zrzutu układu 5x3 na 15 ID figur (z automatycznym dopasowaniem przycięcia)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .codebook import Codebook
from .config import Config
from .features import layout_features


@dataclass
class QueryResult:
    codes: np.ndarray        # (15,) ID figur
    distances: np.ndarray    # (15,) odległość każdej komórki od prototypu
    box: tuple[int, int, int, int]  # użyty prostokąt układu (współrzędne zrzutu)
    threshold: float

    @property
    def confident(self) -> bool:
        return bool((self.distances < self.threshold).all())

    def grid(self) -> np.ndarray:
        return self.codes.reshape(3, 5)


def _cost(img_p: np.ndarray, box, cb: Codebook, cfg: Config):
    f = layout_features(img_p, box, cfg)
    ids, d = cb.nearest(f)
    return float(d.sum()), ids, d


def codes_from_layout_image(img: np.ndarray, cb: Codebook, cfg: Config, search: float = 0.12) -> QueryResult:
    """Zrzut samego układu 5x3. Krawędzie wycinka są dopasowywane (±`search` rozmiaru),
    bo ręczne wycięcie rzadko trafia co do piksela."""
    if img is None or img.size == 0:
        raise ValueError("Pusty obraz zapytania")
    h, w = img.shape[:2]
    pw, ph = int(w * search) + 2, int(h * search) + 2
    img_p = cv2.copyMakeBorder(img, ph, ph, pw, pw, cv2.BORDER_REPLICATE)
    # krawędzie: lewa, górna, prawa, dolna (w pikselach obrazu z marginesem)
    edges = [pw, ph, pw + w, ph + h]
    limits = [(0, pw * 2), (0, ph * 2), (pw + w - pw, pw * 2 + w), (ph + h - ph, ph * 2 + h)]

    def box_of(e):
        return e[0], e[1], e[2] - e[0], e[3] - e[1]

    best, _, _ = _cost(img_p, box_of(edges), cb, cfg)
    for step_frac in (0.02, 0.008, 0.003):
        improved = True
        while improved:
            improved = False
            for k in range(4):
                step = max(1, int(round((w if k % 2 == 0 else h) * step_frac)))
                for direction in (-1, 1):
                    while True:
                        cand = list(edges)
                        cand[k] += direction * step
                        lo, hi = limits[k]
                        if not lo <= cand[k] <= hi or cand[2] - cand[0] < w * 0.5 or cand[3] - cand[1] < h * 0.5:
                            break
                        c, _, _ = _cost(img_p, box_of(cand), cb, cfg)
                        if c + 1e-9 < best:
                            best, edges, improved = c, cand, True
                        else:
                            break
    _, ids, d = _cost(img_p, box_of(edges), cb, cfg)
    x, y, bw, bh = box_of(edges)
    return QueryResult(ids.astype(np.int32), d, (x - pw, y - ph, bw, bh), cb.threshold)


def codes_from_frame(frame: np.ndarray, layout_no: int, cb: Codebook, cfg: Config) -> QueryResult:
    """Pełna klatka (zrzut ekranu w rozdzielczości nagrania) + numer układu 1..9."""
    if not 1 <= layout_no <= len(cfg.layouts):
        raise ValueError("Numer układu musi być w zakresie 1..9")
    box = cfg.layouts[layout_no - 1]
    ids, d = cb.nearest(layout_features(frame, box, cfg))
    return QueryResult(ids.astype(np.int32), d, box, cb.threshold)
