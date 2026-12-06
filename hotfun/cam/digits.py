"""Odczyt numerów gier spod układów.

Cyfry są małe i rozmyte, więc nie czytamy ich pojedynczo "na pewno". Wykorzystujemy to,
że 9 numerów na stronie to N, N+1, ..., N+8: wybieramy N, które najlepiej pasuje do
wszystkich widocznych cyfr naraz (dekodowanie z ograniczeniem).
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from pathlib import Path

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
                   shifts=SHIFTS, return_outside: bool = False, band_h: int | None = None):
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
    if band_h and band_h <= w.shape[0]:
        # wyższa ramka: znajdź pionowy pas tekstu o stałej wysokości (numer bywa przesunięty w pionie)
        y0 = int(np.convolve(rp, np.ones(band_h), "valid").argmax())
        y1 = y0 + band_h
    else:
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
                 lengths=(5, 6), band_h: int | None = None) -> dict[int, np.ndarray]:
    """{liczba cyfr: (L, 10) koszty} dla jednego wycinka numeru."""
    out = {}
    if crop is None or crop.size == 0:
        return out
    w = deskew(whiteness(crop))          # przygotowanie obrazu raz, dla wszystkich długości
    for L in lengths:
        r = digit_variants(w, L, return_outside=True, band_h=band_h)
        if r is None:
            continue
        v, outside = r
        out[L] = model.cost(v) + OUTSIDE_PENALTY * outside
    return out


def page_costs(model: DigitModel, crops: list[np.ndarray | None], lengths=(5, 6),
               band_h: int | None = None) -> dict[int, dict]:
    """{pozycja 0..8: {liczba cyfr: (L, 10) koszty}} dla widocznych numerów strony."""
    out = {}
    for i, c in enumerate(crops):
        nc = number_costs(model, c, lengths, band_h)
        if nc:
            out[i] = nc
    return out


def _by_len(cm) -> dict[int, np.ndarray]:
    """Zgodność wstecz: pojedyncza macierz (L, 10) = numer o L cyfrach."""
    return cm if isinstance(cm, dict) else {cm.shape[0]: cm}


_POW10 = 10 ** np.arange(1, 13, dtype=np.int64)


def _n_digits_of(v: np.ndarray) -> np.ndarray:
    """Liczba cyfr każdej liczby (0 -> 1)."""
    return 1 + np.searchsorted(_POW10, v, side="right")


_PAGE_CACHE: dict = {}


def _page_tensors(costs: dict):
    """Dla strony: pozycje widocznych numerów i tablice kosztów {L: (n_vis, L, 10)}.
    Brak hipotezy danej długości = koszt 2.0 na cyfrę (jak w wersji skalarnej)."""
    key = id(costs)
    hit = _PAGE_CACHE.get(key)
    if hit is not None and hit[0] is costs:
        return hit[1]
    pos = np.array(sorted(costs), np.int64)
    lengths = sorted({L for cm in costs.values() for L in _by_len(cm)})
    M = {}
    for L in lengths:
        arr = np.full((len(pos), L, 10), 2.0)
        for r, i in enumerate(pos):
            cm = _by_len(costs[int(i)])
            if L in cm:
                arr[r] = cm[L]
        M[L] = arr
    val = (pos, M)
    if len(_PAGE_CACHE) > 64:
        _PAGE_CACHE.clear()
    _PAGE_CACHE[key] = (costs, val)
    return val


def emission_many(costs: dict, ns, n_digits: int = 6) -> np.ndarray:
    """Wektorowo: średni koszt cyfry dla wielu kandydatów n naraz (jak `emission`)."""
    ns = np.asarray(ns, np.int64)
    pos, M = _page_tensors(costs)
    V = ns[:, None] + pos[None, :]                       # (C, n_vis) numery na pozycjach
    L = _n_digits_of(np.maximum(V, 0))
    tot = 2.0 * L.astype(np.float64)                     # domyślnie: długość bez hipotezy
    rows = np.arange(len(pos))[None, :]
    for Lv, arr in M.items():
        sel = L == Lv
        if not sel.any():
            continue
        c = np.zeros(V.shape)
        for k in range(Lv):
            d = (V // 10 ** (Lv - 1 - k)) % 10
            c += arr[rows, k, d]
        tot = np.where(sel, c, tot)
    out = tot.sum(1) / np.maximum(L.sum(1), 1)
    bad = (ns < 1) | (_n_digits_of(np.maximum(ns + 8, 0)) > n_digits)
    out[bad] = 9.0
    return out


def emission(costs: dict, n: int, n_digits: int = 6) -> float:
    """Średni koszt cyfry, gdy pozycja 1 strony ma numer n (n_digits = maks. liczba cyfr)."""
    return float(emission_many(costs, [n], n_digits)[0])


def _evidence_candidates(costs: dict, n_digits: int, top: int) -> list[int]:
    """Kandydaci z samego odczytu: najlepsze cyfry + warianty z drugą najlepszą cyfrą na jednej pozycji."""
    parts = []
    for i, cm in costs.items():
        for L, m in _by_len(cm).items():
            w = 10 ** np.arange(L - 1, -1, -1, dtype=np.int64)
            o = np.argsort(m, 1)
            b, sec = o[:, 0], o[:, 1]
            base = int(b @ w)
            parts.append(np.concatenate([[base], base + (sec - b) * w]) - i)
    c = np.unique(np.concatenate(parts)) if parts else np.zeros(0, np.int64)
    c = c[c >= 1]
    if not len(c):
        return []
    e = emission_many(costs, c, n_digits)
    order = np.lexsort((c, e))[:top]
    return [int(x) for x in c[order]]


def transition(prev: int, n: int) -> float:
    """Koszt przejścia między kolejnymi stronami. Kierunek jest bez znaczenia: nagrania idą do przodu
    (+9), od tyłu (-9) albo zmieniają kierunek (autor cofa/przewija historię)."""
    d = abs(n - prev)
    if d == 9:
        return 0.0
    if d == 0:
        return 1.0          # ta sama strona widziana dwa razy
    if d in (18, 27):
        return 2.5          # pominięta strona
    return 30.0             # dowolny skok (np. przewinięcie wielu stron, cięcie nagrania)


def _transition_vec(d: np.ndarray, jump: float) -> np.ndarray:
    d = np.abs(d)
    t = np.full(d.shape, jump, np.float64)
    t[(d == 18) | (d == 27)] = 2.5
    t[d == 0] = 1.0
    t[d == 9] = 0.0
    return t


def range_from_name(name: str) -> tuple[int, int] | None:
    """Zakres numerów z nazwy pliku, np. '400-250 czerwona.mp4' -> (250000, 400000),
    '1-125000 czerwona.mp4' -> (1, 125000). Liczby < 1000 oznaczają tysiące. Z zapasem."""
    import re
    m = re.search(r"(\d+)\s*-\s*(\d+)", Path(name).name if not isinstance(name, str) else name.replace("\\", "/").split("/")[-1])
    if not m:
        return None
    a, b = int(m[1]), int(m[2])
    if max(a, b) < 1000:
        a, b = a * 1000, b * 1000
    lo, hi = min(a, b), max(a, b)
    margin = max(2000, int(0.02 * (hi - lo)))
    return max(1, lo - margin), hi + margin


def decode_sequence(all_costs: list[dict[int, np.ndarray]], n_digits: int = 6, top: int = 8,
                    emission_scale: float = 100.0, jump_cost: float | None = None,
                    keep: int = 6, bounds: tuple[int, int] | None = None) -> list[tuple[int | None, float]]:
    """Viterbi po stronach. Zwraca [(numer pozycji 1, średni koszt cyfry)] dla każdej strony.

    Kandydaci na numer strony: odczyt jej cyfr + kontynuacja najlepszych hipotez z poprzedniej
    strony (+9, 0, +18) + cofnięcie z następnej (-9). Dzięki temu nawet źle odczytany blok
    stron może zostać "przeciągnięty" ciągłością numeracji.
    """
    jump = transition(0, 10 ** 9) if jump_cost is None else jump_cost
    n_pages = len(all_costs)
    ev = [(_evidence_candidates(c, n_digits, top) if c else []) for c in all_costs]
    back: list[dict[int, int | None]] = [{} for _ in range(n_pages)]
    S_n = np.zeros(0, np.int64)      # stany (numery) po poprzedniej stronie
    S_c = np.zeros(0, np.float64)    # ich koszty
    prev_k = None
    n_states = max(keep * 4, 24)
    for k in range(n_pages):
        if not all_costs[k]:
            continue
        gap = 1 if prev_k is None else k - prev_k
        cand = set(ev[k])
        if k + 1 < n_pages:
            cand |= {c + dd for c in ev[k + 1][:3] for dd in (-9, 9)}
        if len(S_n):
            best = S_n[np.lexsort((S_n, S_c))[:keep]]
            for st in best:
                for sgn in (1, -1):              # nagranie może iść w przód albo od tyłu
                    base = int(st) + sgn * 9 * gap
                    cand |= {base, base - 9, base + 9}
                cand.add(int(st))
        C = np.array(sorted(n for n in cand if n >= 0), np.int64)
        if bounds is not None:       # zakres pliku (np. z nazwy): numer strony musi się w nim mieścić
            C = C[(C >= bounds[0]) & (C + 8 <= bounds[1])]
        if not len(C):
            continue
        e = emission_scale * emission_many(all_costs[k], C, n_digits)
        if len(S_n):
            w = 1.0 if gap == 1 else 0.7
            # strony bez numerów pomiędzy: dopuszczamy ciąg w przód albo w tył
            d1 = (C[:, None] - 9 * (gap - 1)) - S_n[None, :]
            d2 = (C[:, None] + 9 * (gap - 1)) - S_n[None, :]
            tot = S_c[None, :] + w * np.minimum(_transition_vec(d1, jump), _transition_vec(d2, jump))
            j = tot.argmin(1)
            cost = tot[np.arange(len(C)), j] + e
            prevs = S_n[j]
        else:
            cost, prevs = e, None
        order = np.lexsort((C, cost))[:n_states]
        S_n, S_c = C[order], cost[order]
        back[k] = {int(C[o]): (int(prevs[o]) if prevs is not None else None) for o in order}
        prev_k = k
    states = dict(zip(S_n.tolist(), S_c.tolist()))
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


def drop_islands(numbers: list, max_len: int = 4, gap: int = 100) -> list:
    """Usuwa krótkie "wyspy" (<= max_len stron, ~1 s), których numer odbiega o > gap od OBU sąsiednich
    fragmentów — to nieczytelne klatki (rozmycie przy przewijaniu), a nie prawdziwe skoki:
    prawdziwy skok w historii trwa dłużej niż kilka stron. Zwraca listę z None dla usuniętych."""
    out = list(numbers)
    idx = [k for k, n in enumerate(numbers) if n is not None]
    runs, i = [], 0                       # ciągi spójnych stron (indeksy w `numbers`)
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and abs(numbers[idx[j + 1]] - numbers[idx[j]]) <= gap:
            j += 1
        runs.append(idx[i:j + 1])
        i = j + 1
    long_runs = [r for r in range(len(runs)) if len(runs[r]) > max_len]
    for r in range(len(runs)):
        run = runs[r]
        if len(run) > max_len:
            continue
        # punkty odniesienia: najbliższe DŁUGIE (wiarygodne) ciągi przed i po wyspie
        prev = [q for q in long_runs if q < r]
        nxt = [q for q in long_runs if q > r]
        if not prev or not nxt:
            continue
        before, after = numbers[runs[prev[-1]][-1]], numbers[runs[nxt[0]][0]]
        if all(abs(numbers[k] - before) > gap and abs(numbers[k] - after) > gap for k in run):
            for k in run:
                out[k] = None
    return out
