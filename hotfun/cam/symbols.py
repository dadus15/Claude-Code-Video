"""Rozpoznawanie figur w komórkach (model z wzorcami, nauczony na nagraniu)."""
from __future__ import annotations

import json
from dataclasses import dataclass

import cv2
import numpy as np

# kod -> nazwa (kody wpisuje użytkownik w zapytaniu)
SYMBOLS = {
    "W": "wiśnie", "C": "cytryna", "P": "pomarańcza", "S": "śliwka", "A": "arbuz",
    "Z": "zielony owoc", "D": "dzwonek", "1": "BAR", "2": "BAR BAR", "3": "BAR BAR BAR",
    "J": "joker (kolorowy)", "R": "robak",
}
CODES = list(SYMBOLS)            # indeks klasy = pozycja na liście
UNKNOWN = -1


def cell_feature(crop: np.ndarray) -> np.ndarray:
    """Komórka (S,S,3) BGR -> wektor cech: mały obraz Lab + histogram odcieni + jasności."""
    c = crop[4:-4, 4:-4]
    lab = cv2.cvtColor(c, cv2.COLOR_BGR2LAB).astype(np.float32)
    small = cv2.resize(lab, (10, 10), interpolation=cv2.INTER_AREA).reshape(-1) / 255.0
    hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].reshape(-1).astype(int)
    s = hsv[..., 1].reshape(-1) / 255.0
    v = hsv[..., 2].reshape(-1) / 255.0
    wgt = s * v
    hh = np.bincount((h * 18 // 180).clip(0, 17), weights=wgt, minlength=18) / (wgt.sum() + 1e-6)
    vh = np.histogram(v, bins=8, range=(0, 1))[0] / len(v)
    return np.concatenate([small, 1.5 * hh, 0.8 * vh]).astype(np.float32)


def cell_features(crops: np.ndarray) -> np.ndarray:
    """Wsadowa wersja `cell_feature` dla (N, S, S, 3) -> (N, D); wynik taki sam, ~kilka razy szybciej."""
    c = np.ascontiguousarray(crops[:, 4:-4, 4:-4])
    n, h, w, _ = c.shape
    tall = c.reshape(n * h, w, 3)
    lab = cv2.cvtColor(tall, cv2.COLOR_BGR2LAB).reshape(n, h, w, 3).astype(np.float32)
    small = np.stack([cv2.resize(lab[i], (10, 10), interpolation=cv2.INTER_AREA) for i in range(n)])
    small = small.reshape(n, -1) / 255.0
    hsv = cv2.cvtColor(tall, cv2.COLOR_BGR2HSV).reshape(n, h * w, 3)
    hh = hsv[..., 0].astype(np.int64)
    s_ = hsv[..., 1] / 255.0
    v = hsv[..., 2] / 255.0
    wgt = s_ * v
    hb = (hh * 18 // 180).clip(0, 17) + 18 * np.arange(n)[:, None]
    hist = np.bincount(hb.ravel(), weights=wgt.ravel(), minlength=18 * n).reshape(n, 18)
    hist = hist / (wgt.sum(1, keepdims=True) + 1e-6)
    vb = np.minimum((v * 8).astype(np.int64), 7) + 8 * np.arange(n)[:, None]
    vh = np.bincount(vb.ravel(), minlength=8 * n).reshape(n, 8) / (h * w)
    return np.concatenate([small, 1.5 * hist, 0.8 * vh], axis=1).astype(np.float32)


@dataclass
class SymbolModel:
    centroids: np.ndarray    # (K, D)
    labels: np.ndarray       # (K,) indeks klasy w CODES albo -1 (śmieci: odblask, strzałka)

    def save(self, path) -> None:
        np.savez_compressed(path, centroids=self.centroids, labels=self.labels, codes=json.dumps(CODES))

    @classmethod
    def load(cls, path) -> "SymbolModel":
        z = np.load(path)
        if json.loads(str(z["codes"])) != CODES:
            raise ValueError("Model figur ma inny zestaw kodów niż program")
        return cls(z["centroids"], z["labels"])

    @classmethod
    def fit(cls, feats: np.ndarray, labels: np.ndarray, per_class: int = 8, seed: int = 0) -> "SymbolModel":
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-3)
        cv2.setRNGSeed(seed)
        C, L = [], []
        for k in sorted(set(labels.tolist())):
            X = feats[labels == k].astype(np.float32)
            n = int(min(per_class, max(1, len(X) // 30)))
            if n == 1:
                C.append(X.mean(0, keepdims=True))
            else:
                _, _, cent = cv2.kmeans(X, n, None, crit, 2, cv2.KMEANS_PP_CENTERS)
                C.append(cent)
            L += [k] * len(C[-1])
        return cls(np.concatenate(C).astype(np.float32), np.array(L, np.int32))

    def predict(self, feats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Zwraca (klasa, pewność 0..1). Klasa -1 = nieczytelne (odblask, zasłonięte)."""
        c = self.centroids
        d = (feats ** 2).sum(1)[:, None] + (c ** 2).sum(1)[None] - 2.0 * feats @ c.T
        d = np.maximum(d, 0)
        classes = sorted(set(self.labels.tolist()))
        per = np.stack([d[:, self.labels == k].min(1) for k in classes], 1)
        order = np.argsort(per, 1)
        best = np.array(classes)[order[:, 0]]
        d1 = per[np.arange(len(per)), order[:, 0]]
        d2 = per[np.arange(len(per)), order[:, 1]]
        conf = 1.0 - d1 / (d2 + 1e-9)
        return best.astype(np.int32), conf.astype(np.float32)


def codes_to_text(codes) -> str:
    return "".join(CODES[c] if c >= 0 else "?" for c in codes)


def parse_query(text: str) -> np.ndarray:
    """'WCPSA ZD123 J7WCC' (dowolne odstępy, '/' lub nowe wiersze) -> 15 indeksów klas; '?' = dowolna."""
    t = [ch for ch in text.upper().replace("/", " ") if not ch.isspace() and ch not in ",;|"]
    if len(t) != 15:
        raise ValueError(f"Układ musi mieć 15 figur (5x3), podano {len(t)}: {''.join(t)}")
    out = []
    for ch in t:
        if ch == "?":
            out.append(UNKNOWN)
        elif ch in CODES:
            out.append(CODES.index(ch))
        else:
            raise ValueError(f"Nieznany kod figury '{ch}'. Dozwolone: {' '.join(CODES)} oraz ? (dowolna)")
    return np.array(out, np.int32)
