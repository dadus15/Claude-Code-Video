"""Profil automatu: klatka wzorcowa, prostowanie perspektywy i położenie komórek/numerów."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from ..imageio import imread


@dataclass
class Profile:
    root: Path
    reference: np.ndarray            # klatka wzorcowa BGR
    H_ref: np.ndarray                # homografia: klatka wzorcowa -> płótno kanoniczne
    canvas: tuple[int, int]          # (szer, wys) płótna kanonicznego
    cells: np.ndarray                # (9, 15, 2) środki komórek na płótnie
    numbers: np.ndarray              # (9, 2) środki numerów gier na płótnie
    cell_size: int
    number_size: tuple[int, int]
    sample_fps: float
    change_threshold: float
    min_page_samples: int
    min_inliers: int
    number_lengths: tuple = (5, 6)   # dopuszczalne liczby cyfr numeru gry
    raw: dict = field(default_factory=dict)
    # dodatkowe wzorce (inne ujęcia tej samej maszyny): lista (obraz BGR, homografia wzorzec -> płótno)
    extra_refs: list = field(default_factory=list)

    @property
    def references(self) -> list:
        """Wszystkie wzorce: [(obraz, H_ref)], pierwszy = główny."""
        return [(self.reference, self.H_ref)] + list(self.extra_refs)

    @classmethod
    def load(cls, path: str | Path) -> "Profile":
        path = Path(path)
        root = path if path.is_dir() else path.parent
        js = root / "profile.json" if path.is_dir() else path
        d = json.loads(js.read_text(encoding="utf-8"))
        ref = imread(root / d["reference_image"])
        gx, gy, gw, gh = d["grid_rect"]
        dst = np.float32([[gx, gy], [gx + gw, gy], [gx + gw, gy + gh], [gx, gy + gh]])
        H = cv2.getPerspectiveTransform(np.float32(d["reference_corners"]), dst)
        extra = []
        for e in d.get("extra_references", []):
            extra.append((imread(root / e["image"]), cv2.getPerspectiveTransform(np.float32(e["corners"]), dst)))
        return cls(root, ref, H, tuple(d["canvas"]), np.array(d["cells"], np.float32),
                   np.array(d["numbers"], np.float32), int(d["cell_size"]), tuple(d["number_size"]),
                   float(d["sample_fps"]), float(d["change_threshold"]), int(d["min_page_samples"]),
                   int(d["min_inliers"]), tuple(d.get("number_lengths", (5, 6))), d, extra)

    @property
    def symbols(self) -> dict:
        """Kody i nazwy figur tej maszyny (profil może mieć własny zestaw; domyślnie Hot Fun)."""
        from .symbols import SYMBOLS
        sy = self.raw.get("symbols")
        return {k: v for k, v in sy} if sy else dict(SYMBOLS)

    def model_path(self, name: str) -> Path:
        return self.root / name

    # --- wycinki z płótna kanonicznego ---
    def cell_crops(self, canvas_img: np.ndarray) -> np.ndarray:
        """(9, 15, S, S, 3) wycinki komórek."""
        s = self.cell_size
        h = s // 2
        out = np.zeros((9, 15, s, s, 3), np.uint8)
        for i in range(9):
            for j in range(15):
                x, y = self.cells[i, j]
                x0, y0 = int(round(x)) - h, int(round(y)) - h
                out[i, j] = canvas_img[y0:y0 + s, x0:x0 + s]
        return out

    def cell_valid(self, valid_mask: np.ndarray, min_frac: float = 0.9) -> np.ndarray:
        """(9, 15) bool: czy komórka była w kadrze kamery."""
        s, h = self.cell_size, self.cell_size // 2
        out = np.zeros((9, 15), bool)
        for i in range(9):
            for j in range(15):
                x, y = self.cells[i, j]
                x0, y0 = int(round(x)) - h, int(round(y)) - h
                out[i, j] = (valid_mask[y0:y0 + s, x0:x0 + s] > 0).mean() >= min_frac
        return out

    def number_crops(self, canvas_img: np.ndarray) -> list[np.ndarray]:
        w, h = self.number_size
        out = []
        for x, y in self.numbers:
            x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
            out.append(canvas_img[y0:y0 + h, x0:x0 + w].copy())
        return out
