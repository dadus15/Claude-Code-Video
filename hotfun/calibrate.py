"""Kalibracja: gdzie na klatce leży 9 układów 5x3."""
from __future__ import annotations

import cv2
import numpy as np

from .config import Box, Config, layouts_from_grid
from .features import cell_boxes


def draw_preview(frame: np.ndarray, cfg: Config) -> np.ndarray:
    """Klatka z naniesionymi układami (zielone), komórkami (żółte) i obszarem cech (czerwone)."""
    from .features import inner
    img = frame.copy()
    for n, lay in enumerate(cfg.layouts, 1):
        for b in cell_boxes(lay, cfg.rows, cfg.cols):
            x, y, w, h = b
            cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), (0, 255, 255), 1)
            ix, iy, iw, ih = inner(b, cfg.cell_margin)
            cv2.rectangle(img, (ix, iy), (ix + iw - 1, iy + ih - 1), (0, 0, 255), 1)
        x, y, w, h = lay
        cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), (0, 255, 0), 2)
        cv2.putText(img, str(n), (x + 4, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4)
        cv2.putText(img, str(n), (x + 4, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    return img


def parse_box(s: str) -> Box:
    vals = [int(round(float(v))) for v in s.replace(" ", "").split(",")]
    if len(vals) != 4:
        raise ValueError(f"Oczekiwano x,y,szer,wys — jest: {s}")
    return tuple(vals)


def interactive(frame: np.ndarray) -> list[Box]:
    """Dwa zaznaczenia myszą: cała siatka 3x3, potem układ nr 1 (lewy górny)."""
    try:
        win = "Hot Fun - kalibracja"
        print("1) Zaznacz myszą CAŁĄ siatkę 9 układów (od lewego górnego rogu układu 1 do prawego dolnego układu 9),"
              " ENTER = zatwierdź.")
        g = cv2.selectROI(win, frame, showCrosshair=True)
        print("2) Zaznacz sam układ nr 1 (lewy górny, 5x3 figur), ENTER = zatwierdź.")
        l1 = cv2.selectROI(win, frame, showCrosshair=True)
        cv2.destroyAllWindows()
    except cv2.error as e:
        raise RuntimeError("Brak okienek OpenCV (zainstaluj 'opencv-python', nie '-headless') "
                           "albo podaj --grid i --layout-size.") from e
    if g[2] == 0 or l1[2] == 0:
        raise RuntimeError("Przerwano zaznaczanie.")
    return layouts_from_grid(g[0], g[1], g[2], g[3], l1[2], l1[3])
