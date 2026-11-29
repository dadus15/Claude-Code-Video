"""Wykrywanie momentów, gdy bębny stoją (scena = okres stabilnego obrazu)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class Scene:
    t_start: float
    t_end: float
    feats: np.ndarray      # (9, 15, D) cechy reprezentatywnej próbki
    n_samples: int
    payload: Any = None    # np. klatka, z której pochodzą cechy

    def __eq__(self, other):  # porównania w testach po czasach
        return isinstance(other, Scene) and (self.t_start, self.t_end) == (other.t_start, other.t_end)


class SceneDetector:
    """Strumień (czas, cechy) -> lista zakończonych scen.

    Próbka jest "stojąca", gdy KAŻDA ze 135 komórek zmieniła się względem poprzedniej próbki
    o mniej niż `stable_threshold`. Scena = co najmniej `min_stable` kolejnych podobnych próbek.
    """

    def __init__(self, stable_threshold: float, min_stable: int = 2):
        self.thr = stable_threshold
        self.min_stable = max(2, int(min_stable))
        self._prev: np.ndarray | None = None
        self._run_len = 0
        self._run_start = 0.0
        self._last_t = 0.0
        self._rep: tuple[np.ndarray, Any] | None = None

    def push(self, t: float, feats: np.ndarray, payload: Any = None) -> list[Scene]:
        out: list[Scene] = []
        if self._prev is not None and float(np.abs(feats - self._prev).mean(axis=-1).max()) < self.thr:
            self._run_len += 1
        else:
            out = self._close()
            self._run_len, self._run_start = 1, t
        # reprezentant = próbka, która potwierdziła stabilność (obraz już "osiadł")
        if self._run_len == self.min_stable:
            self._rep = (feats, payload)
        self._prev, self._last_t = feats, t
        return out

    def _close(self) -> list[Scene]:
        if self._run_len >= self.min_stable and self._rep is not None:
            sc = Scene(self._run_start, self._last_t, self._rep[0], self._run_len, self._rep[1])
            self._rep = None
            return [sc]
        self._rep = None
        return []

    def flush(self) -> list[Scene]:
        out = self._close()
        self._run_len, self._prev = 0, None
        return out
