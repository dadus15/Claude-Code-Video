"""Konfiguracja: położenie 9 układów na klatce i progi algorytmu."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

Box = tuple[int, int, int, int]  # x, y, szerokość, wysokość (piksele pełnej klatki)


def layouts_from_grid(x: int, y: int, w: int, h: int, layout_w: int, layout_h: int, n: int = 3) -> list[Box]:
    """9 prostokątów układów z prostokąta całej siatki 3x3 i rozmiaru jednego układu.

    Odstęp między układami wynika z różnicy: (w - 3*layout_w) / 2.
    """
    gap_x = (w - n * layout_w) / (n - 1)
    gap_y = (h - n * layout_h) / (n - 1)
    return [(int(round(x + c * (layout_w + gap_x))), int(round(y + r * (layout_h + gap_y))), layout_w, layout_h)
            for r in range(n) for c in range(n)]


@dataclass
class Config:
    layouts: list[Box]                 # 9 układów, kolejność: wierszami od lewego górnego (1..9)
    rows: int = 3                      # wiersze figur w układzie
    cols: int = 5                      # kolumny figur w układzie
    cell_margin: float = 0.12          # ile brzegu komórki pominąć (ramki, sąsiednie figury)
    feature_size: int = 16             # komórka -> 16x16 BGR
    symbol_threshold: float = 0.08     # max odległość (0..1), by uznać dwie komórki za tę samą figurę
    stable_threshold: float = 0.03     # max zmiana komórki między próbkami, by uznać obraz za stojący
    min_stable: int = 2                # ile kolejnych "stojących" próbek tworzy scenę
    sample_fps: float = 5.0            # ile klatek na sekundę analizować
    extra: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.layouts = [tuple(int(v) for v in b) for b in self.layouts]
        if len(self.layouts) != 9:
            raise ValueError(f"Oczekiwano 9 układów, jest {len(self.layouts)}")
        for b in self.layouts:
            if len(b) != 4 or b[2] < self.cols or b[3] < self.rows:
                raise ValueError(f"Nieprawidłowy prostokąt układu: {b}")

    @property
    def cells_per_layout(self) -> int:
        return self.rows * self.cols

    def bbox(self) -> Box:
        """Prostokąt obejmujący wszystkie 9 układów."""
        x0 = min(b[0] for b in self.layouts)
        y0 = min(b[1] for b in self.layouts)
        x1 = max(b[0] + b[2] for b in self.layouts)
        y1 = max(b[1] + b[3] for b in self.layouts)
        return x0, y0, x1 - x0, y1 - y0

    def to_dict(self) -> dict:
        d = asdict(self)
        d["layouts"] = [list(b) for b in self.layouts]
        return d

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def from_dict(cls, d: dict) -> "Config":
        return cls(**d)

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
