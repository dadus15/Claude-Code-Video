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


def digit_variants(crop: np.ndarray, n_digits: int = 6, text_w: int = TEXT_W,
                   shifts=SHIFTS) -> np.ndarray | None:
    """(n_digits, len(shifts), D) cechy cyfr w kilku przesunięciach albo None (brak tekstu)."""
    if crop is None or crop.size == 0 or crop.shape[1] < text_w:
        return None
    w = deskew(whiteness(crop))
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
        d2 = ((slots[:, None, :] - self.templates[None]) ** 2).sum(2)   # (n, T)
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


def decode_page(model: DigitModel, crops: list[np.ndarray], hints: list[int] = ()) -> PageNumber:
    """Wybiera N (numer pozycji 1) najlepiej pasujące do wszystkich widocznych cyfr."""
    nd = model.n_digits
    costs = {}
    for i, c in enumerate(crops):
        s = digit_variants(c, nd)
        if s is not None:
            costs[i] = model.cost(s)
    if not costs:
        return PageNumber(None, 9.9, 0.0, 0)
    cands = set(h for h in hints if h and h > 0)
    for i, cm in costs.items():
        best = cm.argmin(1)
        val = int("".join(map(str, best)))
        cands.add(val - i)
        # warianty z drugą najlepszą cyfrą na jednej pozycji
        second = np.argsort(cm, 1)[:, 1]
        for k in range(nd):
            alt = best.copy()
            alt[k] = second[k]
            cands.add(int("".join(map(str, alt))) - i)
    scored = []
    for n in cands:
        if n < 0:
            continue
        tot = 0.0
        for i, cm in costs.items():
            ds = digits_of(n + i, nd)
            if len(str(n + i)) > nd:
                tot += 99
            tot += float(sum(cm[k, ds[k]] for k in range(nd)))
        scored.append((tot / (len(costs) * nd), n))
    scored.sort()
    best_cost, best_n = scored[0]
    margin = (scored[1][0] - best_cost) if len(scored) > 1 else 1.0
    return PageNumber(best_n, best_cost, margin, len(costs))


# ----------------------------------------------------------------------------- sekwencja stron
def page_costs(model: DigitModel, crops: list[np.ndarray | None]) -> dict[int, np.ndarray]:
    """{pozycja 0..8: (n_digits, 10) koszty} dla widocznych numerów strony."""
    out = {}
    for i, c in enumerate(crops):
        v = digit_variants(c, model.n_digits) if c is not None else None
        if v is not None:
            out[i] = model.cost(v)
    return out


def emission(costs: dict[int, np.ndarray], n: int, n_digits: int) -> float:
    """Średni koszt cyfry, gdy pozycja 1 strony ma numer n."""
    if n < 0 or len(str(n + 8)) > n_digits:
        return 9.0
    tot = 0.0
    for i, cm in costs.items():
        for k, d in enumerate(digits_of(n + i, n_digits)):
            tot += float(cm[k, d])
    return tot / (n_digits * len(costs))


def _evidence_candidates(costs: dict[int, np.ndarray], n_digits: int, top: int) -> list[int]:
    cands = set()
    for i, cm in costs.items():
        b = cm.argmin(1)
        cands.add(int("".join(map(str, b))) - i)
        sec = np.argsort(cm, 1)[:, 1]
        for k in range(n_digits):
            a = b.copy()
            a[k] = sec[k]
            cands.add(int("".join(map(str, a))) - i)
    sc = sorted((emission(costs, n, n_digits), n) for n in cands)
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
