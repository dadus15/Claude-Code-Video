"""Poprawianie odczytu figur dzięki budowie bębnów.

Każdy bęben automatu ma stałą taśmę figur (ok. 30 pozycji), a układ pokazuje 3 KOLEJNE figury
taśmy. W kolumnie układu (góra, środek, dół) może więc wystąpić tylko kilkadziesiąt "trójek".
Trójkę spoza tej listy daje wyłącznie błąd odczytu (najczęściej cytryna/pomarańcza), a znana
lista pozwala go wskazać i poprawić, a także uzupełnić pola nieczytelne ('?').

Lista trójek jest wyznaczana z bazy: prawdziwe trójki występują tysiące razy, błędne setki razy,
a granicę wyznacza największy skok liczności (zapisywana w profilu: "reel_triplets").
"""
from __future__ import annotations

from collections import Counter

import numpy as np

from .symbols import UNKNOWN

FILLED_CONF = 0.9      # pewność pola uzupełnionego/poprawionego z budowy bębna


def learn_triplets(codes: list[str], min_ratio: float = 2.5, top: int = 80) -> list[list[str]]:
    """Prawidłowe trójki każdego z 5 bębnów z listy odczytanych układów (15 znaków, bez '?')."""
    out = []
    for r in range(5):
        cnt = Counter(c[r] + c[5 + r] + c[10 + r] for c in codes if "?" not in (c[r], c[5 + r], c[10 + r]))
        items = cnt.most_common(top)
        if len(items) < 3:
            out.append([t for t, _ in items]); continue
        n = np.array([v for _, v in items], float)
        ratios = n[:-1] / np.maximum(n[1:], 1)
        k = int(np.argmax(ratios[2:])) + 2       # co najmniej 3 trójki na bęben
        if ratios[k] < min_ratio:
            raise ValueError(f"bęben {r + 1}: brak wyraźnej granicy między trójkami prawdziwymi a błędnymi")
        out.append(sorted(t for t, _ in items[:k + 1]))
    return out


class ReelChecker:
    def __init__(self, triplets: list[list[str]], codes: list[str]):
        lut = {c: i for i, c in enumerate(codes)}
        self.valid = [np.array([[lut[ch] for ch in t] for t in reel], np.int32) for reel in triplets]
        self.sets = [set(map(tuple, v.tolist())) for v in self.valid]
        pairs = [("C", "P"), ("P", "W"), ("C", "D"), ("D", "P"), ("D", "W"), ("S", "W"), ("A", "C"), ("A", "W"),
                 ("D", "R"), ("P", "R"), ("Z", "C"), ("1", "3")]
        self.confusable = {(lut[a], lut[b]) for a, b in pairs if a in lut and b in lut}
        self.confusable |= {(b, a) for a, b in self.confusable}

    def page_bad_fraction(self, classes: np.ndarray, min_columns: int = 10) -> float:
        """Udział kolumn niezgodnych z bębnami na stronie (9 układów x 15). 0, gdy znanych kolumn za mało."""
        c = np.asarray(classes).reshape(9, 3, 5)
        ok = bad = 0
        for lay in c:
            for r in range(5):
                col = lay[:, r]
                if (col < 0).any():
                    continue
                if self.column_ok(r, col):
                    ok += 1
                else:
                    bad += 1
        return bad / (ok + bad) if ok + bad >= min_columns else 0.0

    def column_ok(self, r: int, col: np.ndarray) -> bool:
        return tuple(int(x) for x in col) in self.sets[r]

    def correct(self, cls: np.ndarray, conf: np.ndarray, max_bad_columns: int = 2):
        """Poprawia jeden układ (15 klas, 15 pewności). Zwraca (klasy, pewności, liczba zmian).

        Kolumna niezgodna z bębnem:
          * jedna zmiana figury wystarcza i jest jednoznaczna (najmniej pewne pole) -> poprawka,
          * inaczej pola sporne -> '?' (lepiej nie wiedzieć niż podać złą figurę).
        Kolumna z '?': uzupełnienie, gdy tylko jedna trójka bębna pasuje do znanych pól.
        Układ z wieloma złymi kolumnami (np. źle dopasowany kadr) zostaje bez zmian.
        """
        cls = cls.copy(); conf = conf.copy()
        cols = [np.array([cls[r], cls[5 + r], cls[10 + r]]) for r in range(5)]
        bad = [r for r in range(5) if (cols[r] >= 0).all() and not self.column_ok(r, cols[r])]
        if len(bad) > max_bad_columns:
            return cls, conf, 0
        changes = 0
        for r in range(5):
            col = cols[r]; idx = np.array([r, 5 + r, 10 + r])
            V = self.valid[r]
            known = col >= 0
            if known.all() and self.column_ok(r, col):
                continue
            diff = ((V != col[None, :]) & known[None, :]).sum(1)
            exact = V[diff == 0]
            if len(exact):
                # brak sprzeczności, są tylko pola '?': uzupełnij te, w których wszystkie pasujące trójki się zgadzają
                for k in np.where(~known)[0]:
                    vals = np.unique(exact[:, k])
                    if len(vals) == 1:
                        cls[idx[k]] = vals[0]; conf[idx[k]] = FILLED_CONF; changes += 1
                continue
            one = V[diff == 1]
            if not len(one):
                continue                              # 2+ błędy w kolumnie: zostaw (rzadkie)
            # która pozycja zmieniana w każdym kandydacie i jak "tania" jest ta zmiana:
            # niska pewność pola + częsta para pomyłek (np. cytryna/pomarańcza) = najbardziej prawdopodobny błąd
            pos = np.array([int(np.where((c != col) & known)[0][0]) for c in one])
            cost = np.array([conf[idx[k]] + (0.0 if (int(col[k]), int(c[k])) in self.confusable else 0.5)
                             for c, k in zip(one, pos)])
            tied = cost <= cost.min() + 1e-6
            pick = one[tied]
            if len({tuple(x) for x in pick[:, known]}) == 1:
                p = pick[0]
                for k in np.where(known & (p != col))[0]:
                    cls[idx[k]] = p[k]; conf[idx[k]] = FILLED_CONF; changes += 1
                for k in np.where(~known)[0]:            # przy okazji pola '?', jeśli jednoznaczne
                    vals = np.unique(pick[:, k])
                    if len(vals) == 1:
                        cls[idx[k]] = vals[0]; conf[idx[k]] = FILLED_CONF; changes += 1
            else:
                # niejednoznaczne: sporne pola oznacz jako nieczytelne (lepiej '?' niż zła figura)
                for k in np.unique(pos[tied]):
                    cls[idx[k]] = UNKNOWN; conf[idx[k]] = 0.0; changes += 1
        return cls, conf, changes


def fix_database(db_path, triplets: list[list[str]]) -> dict:
    """Poprawia figury wszystkich gier w istniejącej bazie (operacja powtarzalna, idempotentna)."""
    import sqlite3
    from .index import _decode_row, db_codes
    from .symbols import codes_to_text
    alphabet = db_codes(db_path)
    rc = ReelChecker(triplets, alphabet)
    db = sqlite3.connect(str(db_path))
    rows = db.execute("SELECT game, codes, conf FROM games").fetchall()
    upd = []
    fields = games = 0
    q_before = sum(c.count("?") for _, c, _ in rows)
    for g, codes, conf in rows:
        cls, cf = _decode_row(codes, conf, alphabet)
        c2, f2, n = rc.correct(cls, cf)
        if n:
            games += 1; fields += n
            upd.append((codes_to_text(c2, alphabet), ",".join(f"{x:.2f}" for x in f2), g))
    db.executemany("UPDATE games SET codes=?, conf=? WHERE game=?", upd)
    db.commit()
    q_after = db.execute("SELECT SUM(LENGTH(codes) - LENGTH(REPLACE(codes, '?', ''))) FROM games").fetchone()[0] or 0
    db.close()
    return {"games": len(rows), "games_changed": games, "fields_changed": fields,
            "unknown_before": q_before, "unknown_after": int(q_after)}


def explain(query: str, found: str, triplets: list[list[str]] | None) -> str:
    """Krótka ocena trafienia: czy różnica to inna gra (inna pozycja bębna), czy możliwy błąd odczytu."""
    diff_cols = sorted({i % 5 for i, (a, b) in enumerate(zip(query, found)) if a != b and "?" not in (a, b)})
    if not diff_cols:
        return "identyczny" if "?" not in found else "zgodny (są pola nieczytelne)"
    if not triplets:
        return ""
    col = lambda s, r: s[r] + s[5 + r] + s[10 + r]
    bad_found = [r for r in diff_cols if "?" not in col(found, r) and col(found, r) not in triplets[r]]
    if bad_found:
        return "możliwy błąd odczytu (bęben " + ", ".join(str(r + 1) for r in bad_found) + ")"
    if all("?" not in col(found, r) for r in diff_cols):
        return "INNA GRA: inna pozycja bębna " + ", ".join(str(r + 1) for r in diff_cols)
    return ""


def invalid_columns(query: str, triplets: list[list[str]] | None) -> list[int]:
    """Bębny (0-4), na których kolumna wpisanego układu jest niemożliwa (pomyłka przy przepisywaniu)."""
    if not triplets:
        return []
    out = []
    for r in range(5):
        c = query[r] + query[5 + r] + query[10 + r]
        if "?" not in c and c not in triplets[r]:
            out.append(r)
    return out
