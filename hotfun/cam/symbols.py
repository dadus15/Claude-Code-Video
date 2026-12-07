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
CODES = list(SYMBOLS)            # domyślny zestaw (Hot Fun); indeks klasy = pozycja na liście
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


# ----------------------------------------------------------------------------- cechy v2 (listek, kształt)
def _hog(gray32: np.ndarray) -> np.ndarray:
    """Histogram kierunków gradientu: siatka 4x4 komórek po 8x8 px, 9 kierunków, normalizacja L2."""
    g = gray32.astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=1), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=1)
    mag = np.sqrt(gx * gx + gy * gy); ang = (np.arctan2(gy, gx) % np.pi) / np.pi * 9
    b = np.minimum(ang.astype(np.int32), 8)
    out = np.zeros((4, 4, 9), np.float32)
    for i in range(4):
        for j in range(4):
            out[i, j] = np.bincount(b[i*8:(i+1)*8, j*8:(j+1)*8].ravel(), weights=mag[i*8:(i+1)*8, j*8:(j+1)*8].ravel(), minlength=9)
    v = out.reshape(-1)
    return v / (np.linalg.norm(v) + 1e-6)
def extra_features(crops):
    """(N,S,S,3) -> mapa zieleni 8x8 (listek, ogonek) + mapa nasycenia 6x6 + HOG 32x32 (kształt)."""
    out = []
    for c in crops:
        c = c[4:-4, 4:-4]
        hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV).astype(np.float32)
        h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
        green = ((h > 35) & (h < 90)).astype(np.float32) * s * v
        g8 = cv2.resize(green, (8, 8), interpolation=cv2.INTER_AREA).reshape(-1) * 3.0
        sat6 = cv2.resize(s * v, (6, 6), interpolation=cv2.INTER_AREA).reshape(-1)
        gray = cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), (32, 32), interpolation=cv2.INTER_AREA)
        out.append(np.concatenate([g8, sat6, _hog(gray) * 1.5]))
    return np.array(out, np.float32)


def leaf_score(c: np.ndarray) -> float:
    """Udział wyraźnej zieleni (listek pomarańczy) w komórce, bez dolnego brzegu (ramka/linia)."""
    hsv = cv2.cvtColor(c[3:-8, 3:-3], cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    return float(((h > 38) & (h < 85) & (s > 0.35) & (v > 0.35)).mean())


@dataclass
class SymbolModel:
    centroids: np.ndarray    # (K, D)
    labels: np.ndarray       # (K,) indeks klasy w self.codes albo -1 (śmieci: odblask, strzałka)
    codes: list | None = None   # kody figur tej maszyny (domyślnie Hot Fun)
    row_weight: float = 0.0     # >0: cechy uzupełnione o rząd układów (0..2) — wzorce osobne dla oświetlenia
    net: dict | None = None     # sieć neuronowa (zamiast centroidów): W1 b1 W2 b2 mu sd classes

    def __post_init__(self):
        if self.codes is None:
            self.codes = list(CODES)

    def save(self, path) -> None:
        extra = {f"net_{k}": v for k, v in (self.net or {}).items()}
        np.savez_compressed(path, centroids=self.centroids, labels=self.labels, codes=json.dumps(self.codes),
                            row_weight=self.row_weight, **extra)

    @classmethod
    def load(cls, path) -> "SymbolModel":
        z = np.load(path)
        rw = float(z["row_weight"]) if "row_weight" in z.files else 0.0
        net = {k[4:]: z[k] for k in z.files if k.startswith("net_")} or None
        return cls(z["centroids"], z["labels"], json.loads(str(z["codes"])), rw, net)

    # --- jedna funkcja dla wszystkich rodzajów modeli: wycinki komórek -> (klasa, pewność) ---
    def classify(self, crops: np.ndarray, rows: np.ndarray | None = None, cols: np.ndarray | None = None,
                 col_rules: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
        """crops (N,S,S,3). Sieć: pewność = prawdopodobieństwo klasy (0..1); centroidy: margines.
        `col_rules` {kod: [dozwolone kolumny 0-4]} + `cols` (kolumna każdej komórki): figura poza
        swoimi kolumnami jest niemożliwa (np. robak tylko na 3. bębnie)."""
        f = cell_features(crops)
        if self.net is None:
            return self.predict(self.with_rows(f, rows if rows is not None else np.zeros(len(f), int)))
        x = np.hstack([f, extra_features(crops)])
        z = ((x - self.net["mu"]) / self.net["sd"]).astype(np.float32)
        h = np.maximum(z @ self.net["W1"] + self.net["b1"], 0)
        o = h @ self.net["W2"] + self.net["b2"]
        o -= o.max(1, keepdims=True)
        pr = np.exp(o)
        pr /= pr.sum(1, keepdims=True)
        if col_rules and cols is not None:
            classes = list(self.net["classes"])
            for code, allowed in col_rules.items():
                if code in self.codes and self.codes.index(code) in classes:
                    ci = classes.index(self.codes.index(code))
                    pr[~np.isin(cols, allowed), ci] = 0.0
            pr /= pr.sum(1, keepdims=True)
        k = pr.argmax(1)
        cls = self.net["classes"][k].astype(np.int32)
        conf = pr[np.arange(len(k)), k].astype(np.float32)
        if "leaf_guard" in self.net:      # figura bez listka (np. cytryna) z wyraźną zielenią: niepewna
            gcls, gth = int(self.net["leaf_guard"][0]), float(self.net["leaf_guard"][1])
            for i in np.where(cls == gcls)[0]:
                if leaf_score(crops[i]) >= gth:
                    conf[i] = 0.0
        return cls, conf

    def with_rows(self, feats: np.ndarray, rows: np.ndarray) -> np.ndarray:
        """Dokleja do cech informację o rzędzie układów (gdy model jej używa)."""
        if self.row_weight <= 0:
            return feats
        oh = np.zeros((len(feats), 3), np.float32)
        oh[np.arange(len(feats)), np.clip(rows, 0, 2)] = self.row_weight
        return np.hstack([feats, oh])

    @classmethod
    def fit(cls, feats: np.ndarray, labels: np.ndarray, per_class: int = 8, seed: int = 0,
            codes: list | None = None, rows: np.ndarray | None = None, row_weight: float = 0.0) -> "SymbolModel":
        if row_weight > 0 and rows is not None:
            feats = cls(np.zeros((1, 1)), np.zeros(1), codes, row_weight).with_rows(feats, rows)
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
        return cls(np.concatenate(C).astype(np.float32), np.array(L, np.int32), codes,
                   row_weight if rows is not None else 0.0)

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


def codes_to_text(classes, codes: list | None = None) -> str:
    codes = codes or CODES
    return "".join(codes[c] if c >= 0 else "?" for c in classes)


def parse_query(text: str, codes: list | None = None) -> np.ndarray:
    """'WCPSA ZD123 J7WCC' (dowolne odstępy, '/' lub nowe wiersze) -> 15 indeksów klas; '?' = dowolna."""
    codes = codes or CODES
    t = [ch for ch in text.upper().replace("/", " ") if not ch.isspace() and ch not in ",;|"]
    if len(t) != 15:
        raise ValueError(f"Układ musi mieć 15 figur (5x3), podano {len(t)}: {''.join(t)}")
    out = []
    for ch in t:
        if ch == "?":
            out.append(UNKNOWN)
        elif ch in codes:
            out.append(codes.index(ch))
        else:
            raise ValueError(f"Nieznany kod figury '{ch}'. Dozwolone: {' '.join(codes)} oraz ? (dowolna)")
    return np.array(out, np.int32)
