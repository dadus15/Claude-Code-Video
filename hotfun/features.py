"""Zamiana komórek (figur) na wektory cech."""
from __future__ import annotations

import cv2
import numpy as np

from .config import Box, Config


def cell_boxes(layout: Box, rows: int = 3, cols: int = 5) -> list[Box]:
    """15 prostokątów komórek układu, wierszami (indeks = wiersz*5 + kolumna)."""
    x, y, w, h = layout
    out = []
    for r in range(rows):
        y0, y1 = y + r * h // rows, y + (r + 1) * h // rows
        for c in range(cols):
            x0, x1 = x + c * w // cols, x + (c + 1) * w // cols
            out.append((x0, y0, x1 - x0, y1 - y0))
    return out


def inner(box: Box, margin: float) -> Box:
    x, y, w, h = box
    mx, my = int(round(w * margin)), int(round(h * margin))
    return x + mx, y + my, max(1, w - 2 * mx), max(1, h - 2 * my)


def cell_feature(img: np.ndarray, box: Box, size: int) -> np.ndarray:
    x, y, w, h = box
    sub = img[y:y + h, x:x + w]
    if sub.shape[0] == 0 or sub.shape[1] == 0:
        raise ValueError(f"Komórka {box} poza obrazem {img.shape[:2]}")
    small = cv2.resize(sub, (size, size), interpolation=cv2.INTER_AREA)
    return small.reshape(-1).astype(np.float32) * (1.0 / 255.0)


def layout_features(img: np.ndarray, layout: Box, cfg: Config) -> np.ndarray:
    """(15, D) cech dla jednego układu."""
    return np.stack([cell_feature(img, inner(b, cfg.cell_margin), cfg.feature_size)
                     for b in cell_boxes(layout, cfg.rows, cfg.cols)])


class SceneExtractor:
    """Szybkie wycinanie 135 komórek z klatki (lub z wycinka siatki o przesunięciu `origin`)."""

    def __init__(self, cfg: Config, origin: tuple[int, int] = (0, 0)):
        self.cfg = cfg
        ox, oy = origin
        self.cells = [[inner((b[0] - ox, b[1] - oy, b[2], b[3]), cfg.cell_margin)
                       for b in cell_boxes(lay, cfg.rows, cfg.cols)] for lay in cfg.layouts]
        self.full_cells = [[(b[0] - ox, b[1] - oy, b[2], b[3]) for b in cell_boxes(lay, cfg.rows, cfg.cols)]
                           for lay in cfg.layouts]

    def features(self, img: np.ndarray) -> np.ndarray:
        """(9, 15, D) float32."""
        s = self.cfg.feature_size
        out = np.empty((len(self.cells), self.cfg.cells_per_layout, s * s * 3), np.float32)
        for i, row in enumerate(self.cells):
            for j, b in enumerate(row):
                out[i, j] = cell_feature(img, b, s)
        return out

    def cell_image(self, img: np.ndarray, layout: int, cell: int, size: int = 64) -> np.ndarray:
        x, y, w, h = self.full_cells[layout][cell]
        return cv2.resize(img[y:y + h, x:x + w], (size, size), interpolation=cv2.INTER_AREA)


def scene_features(img: np.ndarray, cfg: Config, origin: tuple[int, int] = (0, 0)) -> np.ndarray:
    return SceneExtractor(cfg, origin).features(img)


def cell_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Średnia bezwzględna różnica po ostatniej osi (0 = identyczne, 1 = skrajnie różne)."""
    return np.abs(a - b).mean(axis=-1)
