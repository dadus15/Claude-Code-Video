"""Słownik figur budowany bez etykiet (online leader clustering)."""
from __future__ import annotations

from typing import Callable

import numpy as np


class Codebook:
    def __init__(self, threshold: float, protos: np.ndarray | None = None, counts: np.ndarray | None = None,
                 samples: list | None = None):
        self.threshold = float(threshold)
        self.protos = protos.astype(np.float32) if protos is not None else None
        self.counts = counts.astype(np.int64) if counts is not None else np.zeros(0, np.int64)
        self.samples: list = list(samples) if samples is not None else [None] * len(self.counts)

    def __len__(self) -> int:
        return 0 if self.protos is None else len(self.protos)

    def _add(self, f: np.ndarray, count: int, sample) -> int:
        f = f.astype(np.float32)[None]
        self.protos = f.copy() if self.protos is None else np.vstack([self.protos, f])
        self.counts = np.append(self.counts, count)
        self.samples.append(sample)
        return len(self.protos) - 1

    def distances(self, feats: np.ndarray) -> np.ndarray:
        """(N, K) odległości do wszystkich prototypów."""
        return np.abs(feats[:, None, :] - self.protos[None, :, :]).mean(axis=2)

    def nearest(self, feats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Najbliższa figura bez tworzenia nowych (do zapytań)."""
        if not len(self):
            raise ValueError("Pusty słownik figur")
        d = self.distances(np.atleast_2d(feats))
        ids = d.argmin(axis=1)
        return ids, d[np.arange(len(ids)), ids]

    def assign(self, feats: np.ndarray, sample_fn: Callable[[int], np.ndarray] | None = None) -> np.ndarray:
        """Przypisz ID każdemu wektorowi; nieznane figury dodaj do słownika."""
        ids = np.empty(len(feats), np.int32)
        for i, f in enumerate(feats):
            if len(self):
                d = np.abs(self.protos - f).mean(axis=1)
                k = int(d.argmin())
                if d[k] < self.threshold:
                    n = min(self.counts[k], 1000)  # średnia krocząca, z ograniczonym "pamiętaniem"
                    self.protos[k] += (f - self.protos[k]) / (n + 1)
                    self.counts[k] += 1
                    ids[i] = k
                    continue
            ids[i] = self._add(f, 1, sample_fn(i) if sample_fn else None)
        return ids

    def merge(self, other: "Codebook") -> np.ndarray:
        """Wchłoń inny słownik; zwraca mapowanie ID other -> ID self."""
        mapping = np.empty(len(other), np.int32)
        for j in range(len(other)):
            f, c = other.protos[j], int(other.counts[j])
            if len(self):
                d = np.abs(self.protos - f).mean(axis=1)
                k = int(d.argmin())
                if d[k] < self.threshold:
                    tot = self.counts[k] + c
                    self.protos[k] = (self.protos[k] * self.counts[k] + f * c) / tot
                    self.counts[k] = tot
                    if self.samples[k] is None:
                        self.samples[k] = other.samples[j]
                    mapping[j] = k
                    continue
            mapping[j] = self._add(f, c, other.samples[j])
        return mapping

    def consolidate(self) -> np.ndarray:
        """Połącz prototypy, które zbiegły się poniżej progu, i ponumeruj figury wg częstości.

        Zwraca mapowanie stare ID -> nowe ID.
        """
        if not len(self):
            return np.zeros(0, np.int32)
        order = np.argsort(-self.counts, kind="stable")
        fresh = Codebook(self.threshold)
        tmp = np.empty(len(self), np.int32)
        for k in order:
            sub = Codebook(self.threshold, self.protos[k:k + 1], self.counts[k:k + 1], [self.samples[k]])
            tmp[k] = fresh.merge(sub)[0]
        self.protos, self.counts, self.samples = fresh.protos, fresh.counts, fresh.samples
        return tmp

    def to_arrays(self) -> dict:
        return {"threshold": self.threshold, "protos": self.protos, "counts": self.counts, "samples": self.samples}

    @classmethod
    def from_arrays(cls, d: dict) -> "Codebook":
        return cls(d["threshold"], d["protos"], d["counts"], d["samples"])
