"""Odczyt numerów gier spod układów.

Cyfry są małe i rozmyte, więc nie czytamy ich pojedynczo "na pewno". Wykorzystujemy to,
że 9 numerów na stronie to N, N+1, ..., N+8: wybieramy N, które najlepiej pasuje do
wszystkich widocznych cyfr naraz (dekodowanie z ograniczeniem).
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

SLOT_W, SLOT_H = 14, 20
SKEW = 0.22          # pochylenie kursywy (tan kąta)
TEXT_W = 89          # szerokość 6-cyfrowego numeru na płótnie kanonicznym [px]
DIGIT_W = TEXT_W / 6 # szerokość jednej cyfry
OUTSIDE_PENALTY = 4.0  # kara (na cyfrę) za "tusz" poza oknem tekstu -> zła liczba cyfr
SHIFTS = (-1, 0, 1)  # drobne przesunięcia każdej cyfry


def whiteness(crop: np.ndarray) -> np.ndarray:
    """Mapa "białości" znormalizowana względem tła wycinka (0..1)."""
    w = crop.astype(np.float32).min(axis=2)
    lo, hi = np.percentile(w, 25), np.percentile(w, 99)
    return np.clip((w - lo) / max(hi - lo, 10.0), 0, 1)


def deskew(w: np.ndarray, s: float = SKEW) -> np.ndarray:
    h = w.shape[0]
    M = np.float32([[1, s, -s * h / 2], [0, 1, 0]])
    return cv2.warpAffine(w, M, (w.shape[1], h), flags=cv2.INTER_LINEAR, borderValue=0)


def _norm(v: np.ndarray) -> np.ndarray:
    v = v - v.mean()
    return v / (np.linalg.norm(v) + 1e-6)


def digit_variants(crop: np.ndarray, n_digits: int = 6, text_w: int | None = None,
                   shifts=SHIFTS, return_outside: bool = False):
    """(n_digits, len(shifts), D) cechy cyfr w kilku przesunięciach albo None (brak tekstu).

    Z `return_outside=True` zwraca też, jaka część "tuszu" leży poza oknem tekstu
    (duża wartość = numer ma więcej cyfr niż `n_digits`)."""
    if text_w is None:
        text_w = int(round(DIGIT_W * n_digits))
    if crop is None or crop.size == 0 or crop.shape[1] < text_w:
        return None
    w = deskew(whiteness(crop)) if crop.ndim == 3 else crop   # 2D = już przygotowana mapa białości
    rp = w.mean(1)
    if rp.max() < 0.15:
        return None
    rows = np.where(rp > 0.35 * rp.max())[0]
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    if y1 - y0 < 5:
        return None
    cp = w[y0:y1].mean(0)
    x0 = int(np.convolve(cp, np.ones(text_w), "valid").argmax())
    out = np.zeros((n_digits, len(shifts), SLOT_H * SLOT_W), np.float32)
    step = text_w / n_digits
    for i in range(n_digits):
        for j, dx in enumerate(shifts):
            a = x0 + step * i + dx
            a0 = int(max(0, np.floor(a)))
            b0 = int(min(w.shape[1], np.ceil(a + step)))
            sl = w[y0:y1, a0:max(b0, a0 + 1)]
            out[i, j] = _norm(cv2.resize(sl, (SLOT_W, SLOT_H), interpolation=cv2.INTER_AREA).reshape(-1))
    if return_outside:
        ink = np.clip(cp - np.percentile(cp, 20), 0, None)
        inside = ink[max(0, x0 - 2):x0 + text_w + 2].sum()
        return out, float(1.0 - inside / (ink.sum() + 1e-6))
    return out


def digit_slots(crop: np.ndarray, n_digits: int = 6) -> np.ndarray | None:
    """(n_digits, D) cechy cyfr (bez przesunięć) — do uczenia."""
    v = digit_variants(crop, n_digits, shifts=(0,))
    return None if v is None else v[:, 0]


@dataclass
class DigitModel:
    templates: np.ndarray   # (T, D) wzorce
    labels: np.ndarray      # (T,) cyfra 0..9 dla każdego wzorca
    n_digits: int = 6

    def save(self, path) -> None:
        np.savez_compressed(path, templates=self.templates, labels=self.labels, n_digits=self.n_digits)

    @classmethod
    def load(cls, path) -> "DigitModel":
        z = np.load(path)
        return cls(z["templates"], z["labels"], int(z["n_digits"]))

    @classmethod
    def fit(cls, samples: np.ndarray, labels: np.ndarray, per_digit: int = 6, n_digits: int = 6,
            seed: int = 0) -> "DigitModel":
        """Kilka wzorców na cyfrę (k-średnich), by objąć różne rozmycia/kąty."""
        rng = np.random.default_rng(seed)
        T, L = [], []
        for d in range(10):
            X = samples[labels == d]
            if len(X) == 0:
                continue
            k = min(per_digit, len(X))
            C = X[rng.choice(len(X), k, replace=False)].copy()
            for _ in range(15):
                a = ((X[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
                for j in range(k):
                    if (a == j).any():
                        C[j] = X[a == j].mean(0)
            T.append(C)
            L += [d] * k
        return cls(np.concatenate(T).astype(np.float32), np.array(L), n_digits)

    def cost(self, slots: np.ndarray) -> np.ndarray:
        """(n, 10) koszt dopasowania pozycji do cyfr (mniej = lepiej). `slots`: (n, D) lub (n, V, D)."""
        if slots.ndim == 3:
            return np.min([self.cost(slots[:, j]) for j in range(slots.shape[1])], axis=0)
        t = self.templates
        d2 = (slots ** 2).sum(1)[:, None] + (t ** 2).sum(1)[None] - 2.0 * slots @ t.T   # (n, T)
        d2 = np.maximum(d2, 0)
        out = np.full((len(slots), 10), 4.0, np.float32)
        for dgt in range(10):
            m = self.labels == dgt
            if m.any():
                out[:, dgt] = d2[:, m].min(1)
        return out


def digits_of(n: int, n_digits: int) -> list[int]:
    s = str(n).zfill(n_digits)[-n_digits:]
    return [int(ch) for ch in s]


@dataclass
class PageNumber:
    base: int | None        # numer gry na pozycji 1 (pozostałe: base+1 .. base+8)
    cost: float             # średni koszt na cyfrę (mniej = pewniej)
    margin: float           # przewaga nad drugim kandydatem
    n_visible: int


def decode_page(model: DigitModel, crops: list[np.ndarray], lengths=(5, 6)) -> PageNumber:
    """Numer pozycji 1 jednej strony (bez kontekstu sąsiednich stron)."""
    costs = page_costs(model, crops, lengths)
    if not costs:
        return PageNumber(None, 9.9, 0.0, 0)
    n, c = decode_sequence([costs], max(lengths))[0]
    return PageNumber(n, c, 0.0, len(costs))


# ----------------------------------------------------------------------------- sekwencja stron
def number_costs(model: DigitModel, crop: np.ndarray | None,
                 lengths=(5, 6)) -> dict[int, np.ndarray]:
    """{liczba cyfr: (L, 10) koszty} dla jednego wycinka numeru."""
    out = {}
    if crop is None or crop.size == 0:
        return out
    w = deskew(whiteness(crop))          # przygotowanie obrazu raz, dla wszystkich długości
    for L in lengths:
        r = digit_variants(w, L, return_outside=True)
        if r is None:
            continue
        v, outside = r
        out[L] = model.cost(v) + OUTSIDE_PENALTY * outside
    return out


def page_costs(model: DigitModel, crops: list[np.ndarray | None], lengths=(5, 6)) -> dict[int, dict]:
    """{pozycja 0..8: {liczba cyfr: (L, 10) koszty}} dla widocznych numerów strony."""
    out = {}
    for i, c in enumerate(crops):
        nc = number_costs(model, c, lengths)
        if nc:
            out[i] = nc
    return out


def _by_len(cm) -> dict[int, np.ndarray]:
    """Zgodność wstecz: pojedyncza macierz (L, 10) = numer o L cyfrach."""
    return cm if isinstance(cm, dict) else {cm.shape[0]: cm}


def emission(costs: dict, n: int, n_digits: int = 6) -> float:
    """Średni koszt cyfry, gdy pozycja 1 strony ma numer n (n_digits = maks. liczba cyfr)."""
    if n < 1 or len(str(n + 8)) > n_digits:
        return 9.0
    tot, cnt = 0.0, 0
    for i, cm in costs.items():
        cm = _by_len(cm)
        s = str(n + i)
        L = len(s)
        if L not in cm:
            tot += 2.0 * L
        else:
            m = cm[L]
            tot += float(sum(m[k, int(ch)] for k, ch in enumerate(s)))
        cnt += L
    return tot / max(cnt, 1)


def _evidence_candidates(costs: dict, n_digits: int, top: int) -> list[int]:
    cands = set()
    for i, cm in costs.items():
        for L, m in _by_len(cm).items():
            b = m.argmin(1)
            cands.add(int("".join(map(str, b))) - i)
            sec = np.argsort(m, 1)[:, 1]
            for k in range(L):
                a = b.copy()
                a[k] = sec[k]
                cands.add(int("".join(map(str, a))) - i)
    sc = sorted((emission(costs, n, n_digits), n) for n in cands if n >= 1)
    return [n for _, n in sc[:top]]


def transition(prev: int, n: int) -> float:
    """Koszt przejścia między kolejnymi stronami (normalnie +9, czyli następna strona)."""
    d = n - prev
    if d == 9:
        return 0.0
    if d == 0:
        return 1.0          # ta sama strona widziana dwa razy
    if d in (18, 27, -9):
        return 2.5          # pominięta strona / cofnięcie
    return 30.0             # dowolny skok (np. przewinięcie wielu stron)


def decode_sequence(all_costs: list[dict[int, np.ndarray]], n_digits: int = 6, top: int = 8,
                    emission_scale: float = 100.0, jump_cost: float | None = None,
                    keep: int = 6) -> list[tuple[int | None, float]]:
    """Viterbi po stronach. Zwraca [(numer pozycji 1, średni koszt cyfry)] dla każdej strony.

    Kandydaci na numer strony: odczyt jej cyfr + kontynuacja najlepszych hipotez z poprzedniej
    strony (+9, 0, +18) + cofnięcie z następnej (-9). Dzięki temu nawet źle odczytany blok
    stron może zostać "przeciągnięty" ciągłością numeracji.
    """
    trans = transition if jump_cost is None else (
        lambda p, n: transition(p, n) if transition(p, n) < 6.0 else jump_cost)
    n_pages = len(all_costs)
    ev = [(_evidence_candidates(c, n_digits, top) if c else []) for c in all_costs]
    back: list[dict[int, int | None]] = [{} for _ in range(n_pages)]
    states: dict[int, float] = {}
    prev_k = None
    for k in range(n_pages):
        if not all_costs[k]:
            continue
        gap = 1 if prev_k is None else k - prev_k
        cand = set(ev[k])
        if k + 1 < n_pages:
            cand |= {c - 9 for c in ev[k + 1][:3]}
        best_states = sorted(states, key=states.get)[:keep]
        for st in best_states:
            base = st + 9 * gap
            cand |= {base, base - 9, base + 9}
        cur: dict[int, float] = {}
        for n in cand:
            if n < 0:
                continue
            e = emission_scale * emission(all_costs[k], n, n_digits)
            if states:
                w = 1.0 if gap == 1 else 0.7
                p, sc = min(((p, s0 + w * trans(p, n - 9 * (gap - 1))) for p, s0 in states.items()),
                            key=lambda x: x[1])
                cur[n] = sc + e
                back[k][n] = p
            else:
                cur[n] = e
                back[k][n] = None
        # przycinanie: zostaw najlepsze hipotezy
        states = dict(sorted(cur.items(), key=lambda x: x[1])[:max(keep * 4, 24)])
        back[k] = {n: back[k][n] for n in states}
        prev_k = k
    out: list[tuple[int | None, float]] = [(None, 9.0)] * n_pages
    n_cur = min(states, key=states.get) if states else None
    for k in range(n_pages - 1, -1, -1):
        if not back[k] or n_cur is None:
            continue
        out[k] = (n_cur, emission(all_costs[k], n_cur, n_digits))
        n_cur = back[k][n_cur]
    for k in range(n_pages):
        if out[k][0] is None:
            for j in range(k - 1, -1, -1):
                if out[j][0] is not None and all_costs[j]:
                    out[k] = (out[j][0] + 9 * (k - j), 9.0)
                    break
    return out
