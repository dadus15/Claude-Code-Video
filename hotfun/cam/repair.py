"""Naprawa źle ponumerowanych bloków stron na podstawie TREŚCI (figur).

Błąd odczytu jednej cyfry (np. 2->3, 5->8) bywa systematyczny w danym oświetleniu, a ciągłość
numeracji przenosi go na cały blok stron. Taki blok "nakłada się" na prawdziwe gry z innego
miejsca nagrania, ale jego figury im przeczą. Prawdziwe cofnięcia/przewinięcia (manipulacje
nagraniem) też się nakładają, ale figury się zgadzają — tych nie ruszamy.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

MAX_STEP = 27            # |różnica| numerów w obrębie jednego ciągu
GAP_STEP = 90            # do ~10 brakujących stron na styku bloków


def _runs(bases: list) -> list[list[int]]:
    runs, cur, prev = [], [], None
    for k, b in enumerate(bases):
        if b is None:
            continue
        if prev is not None and abs(b - prev) > MAX_STEP:
            runs.append(cur)
            cur = []
        cur.append(k)
        prev = b
    if cur:
        runs.append(cur)
    return runs


def _compare(a: np.ndarray, b: np.ndarray) -> tuple[int, int] | None:
    """(zgodne, sprzeczne) dla dwóch obserwacji układu; None, gdy za mało znanych komórek."""
    m = (a >= 0) & (b >= 0)
    if m.sum() < 8:
        return None
    return (1, 0) if (a[m] != b[m]).mean() <= 0.5 else (0, 1)


def _index(bases, classes, runs, skip: int | None = None, shift: int = 0, only: int | None = None):
    obs = defaultdict(list)
    for r, run in enumerate(runs):
        if skip is not None and r == skip:
            continue
        if only is not None and r != only:
            continue
        for k in run:
            for i in range(9):
                obs[bases[k] + shift + i].append((r, classes[k][i]))
    return obs


def run_conflicts(bases, classes, runs):
    """{(blok, inny blok): [zgodne, sprzeczne]} dla par różnych bloków."""
    obs = _index(bases, classes, runs)
    out = defaultdict(lambda: [0, 0])
    for lst in obs.values():
        for a in range(len(lst)):
            for b in range(a + 1, len(lst)):
                ra, ca = lst[a]
                rb, cb = lst[b]
                if ra == rb:
                    continue
                c = _compare(ca, cb)
                if c:
                    for key in ((ra, rb), (rb, ra)):
                        out[key][0] += c[0]
                        out[key][1] += c[1]
    return out


def _score_shift(bases, classes, runs, r, shift):
    """Zgodne/sprzeczne obserwacje bloku r po przesunięciu o `shift` względem pozostałych bloków."""
    others = _index(bases, classes, runs, skip=r)
    ok = bad = 0
    for k in runs[r]:
        for i in range(9):
            for _, c in others.get(bases[k] + shift + i, []):
                v = _compare(classes[k][i], c)
                if v:
                    ok += v[0]
                    bad += v[1]
    return ok, bad


def repair(bases: list, classes: list, min_conflicts: int = 20, max_rounds: int = 5) -> tuple[list, list[str]]:
    """bases: numer pozycji 1 każdej strony (albo None), classes: (9,15) figury strony.
    Zwraca (poprawione numery, opis zmian)."""
    bases = list(bases)
    notes = []
    for _ in range(max_rounds):
        runs = _runs(bases)
        conf = run_conflicts(bases, classes, runs)
        bad_pairs = [(r, o, v) for (r, o), v in conf.items() if v[1] >= min_conflicts and v[1] > 4 * v[0]]
        if not bad_pairs:
            break
        # w każdej sprzecznej parze podejrzany jest KRÓTSZY blok
        suspects = sorted({r if len(runs[r]) < len(runs[o]) else o for r, o, _ in bad_pairs}, key=lambda r: len(runs[r]))
        changed = False
        for r in suspects:
            run = runs[r]
            first, last = bases[run[0]], bases[run[-1]]
            cand = set()
            for nb in (r - 1, r + 1):          # przesunięcia dające ciągłość z sąsiednim blokiem
                if 0 <= nb < len(runs):
                    edge = bases[runs[nb][-1]] if nb < r else bases[runs[nb][0]]
                    mine = first if nb < r else last
                    for step in (-9, 9, -18, 18):
                        cand.add(edge + step - mine)
                    for p10 in (1, 10, 100, 1000, 10000, 100000):   # pomyłka jednej cyfry
                        for m in range(1, 10):
                            for sg in (-1, 1):
                                cand.add(sg * m * p10)
            best = None
            for sh in sorted(cand):
                if sh == 0 or min(bases[k] + sh for k in run) < 1:
                    continue
                ok, bad = _score_shift(bases, classes, runs, r, sh)
                # ciągłość z OBOMA sąsiadami po przesunięciu (blok wypełnia lukę bez szwu)
                both = 0 < r < len(runs) - 1 and \
                    abs(bases[runs[r - 1][-1]] - (first + sh)) <= MAX_STEP and \
                    abs(bases[runs[r + 1][0]] - (last + sh)) <= MAX_STEP
                a, b = str(first), str(first + sh)
                ndig = sum(x != y for x, y in zip(a.zfill(len(b)), b.zfill(len(a)))) + abs(len(a) - len(b))
                # blok mieści się DOKŁADNIE między sąsiadami (na brzegach mogło przepaść kilka stron),
                # a przesunięcie to pomyłka jednej cyfry i żadna figura się nie kłóci
                fits = False
                if 0 < r < len(runs) - 1 and bad == 0 and ndig == 1 and len(run) >= 3:
                    pe, ne = bases[runs[r - 1][-1]], bases[runs[r + 1][0]]
                    lo_b, hi_b = sorted((first + sh, last + sh))
                    near = min(abs(pe - (first + sh)), abs(ne - (last + sh))) <= GAP_STEP
                    inside = min(pe, ne) < lo_b and hi_b < max(pe, ne)
                    same_dir = (last - first) * (ne - pe) >= 0
                    fits = near and inside and same_dir
                if (ok >= 5 and bad <= 0.1 * (ok + bad)) or (both and bad == 0) or fits:
                    # przy remisie: przesunięcie odpowiadające pomyłce jak najmniejszej liczby cyfr
                    both = both or fits
                    key = (ok, both, -ndig)
                    if best is None or key > best[4]:
                        best = (sh, ok, bad, both, key)
            if best:
                for k in run:
                    bases[k] += best[0]
                notes.append(f"blok {len(run)} stron {first}→{last}: przesunięty o {best[0]:+d} "
                             f"(figury zgodne {best[1]}, sprzeczne {best[2]}"
                             + (", ciągłość z obu stron)" if best[3] else ")"))
            else:
                for k in run:
                    bases[k] = None
                notes.append(f"blok {len(run)} stron {first}→{last}: sprzeczny z resztą nagrania, odrzucony")
            changed = True
            break                               # po każdej zmianie przelicz bloki od nowa
        if not changed:
            break
    return bases, notes


def repair_pages(bases: list, classes: list, max_rounds: int = 3) -> tuple[list, list[str]]:
    """Poprawka pojedynczych stron przesuniętych o 1–3 strony (±9/±18/±27): strona, której figury
    przeczą innym obserwacjom tych samych gier, a po przesunięciu się z nimi zgadzają."""
    bases = list(bases)
    fixed = dropped = 0
    for _ in range(max_rounds):
        obs = defaultdict(list)
        for k, b in enumerate(bases):
            if b is not None:
                for i in range(9):
                    obs[b + i].append((k, classes[k][i]))

        def score(k, sh):
            ok = bad = 0
            for i in range(9):
                for kk, c in obs.get(bases[k] + sh + i, []):
                    if kk == k:
                        continue
                    v = _compare(classes[k][i], c)
                    if v:
                        ok += v[0]
                        bad += v[1]
            return ok, bad

        changes = {}
        for k, b in enumerate(bases):
            if b is None:
                continue
            ok, bad = score(k, 0)
            if bad < 3 or bad <= ok:
                continue
            best = None
            for sh in (-9, 9, -18, 18, -27, 27):
                o2, b2 = score(k, sh)
                if o2 >= 3 and b2 <= 0.1 * (o2 + b2) and (best is None or o2 > best[1]):
                    best = (sh, o2)
            changes[k] = best[0] if best else None
        if not changes:
            break
        for k, sh in changes.items():
            if sh is None:
                bases[k] = None
                dropped += 1
            else:
                bases[k] += sh
                fixed += 1
    notes = []
    if fixed or dropped:
        notes.append(f"pojedyncze strony: poprawiono numer {fixed}, odrzucono sprzecznych {dropped}")
    return bases, notes
