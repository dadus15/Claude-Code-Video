"""Tryb kamery: odczyt numerów, figury, sekwencja stron, wyszukiwanie."""
import json
import sqlite3
from pathlib import Path

import cv2
import numpy as np
import pytest

from hotfun.cam import digits as D
from hotfun.cam.index import SCHEMA, analyze_page, merge_observations, search
from hotfun.cam.pages import Page
from hotfun.cam.profile import Profile
from hotfun.cam.symbols import CODES, UNKNOWN, SymbolModel, codes_to_text, parse_query

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "data" / "hotfun"


# ---------- kody figur ----------
def test_parse_query_formats():
    a = parse_query("S2PZZ 2PR13 A3WPP")
    assert codes_to_text(a) == "S2PZZ2PR13A3WPP"
    assert list(parse_query("s 2 p z z / 2 p r 1 3 / a 3 w p p")) == list(a)
    assert parse_query("?????" * 3).tolist() == [UNKNOWN] * 15


@pytest.mark.parametrize("bad", ["S2PZZ 2PR13 A3WP", "S2PZZ 2PR13 A3WPX"])
def test_parse_query_errors(bad):
    with pytest.raises(ValueError):
        parse_query(bad)


# ---------- sekwencja numerów ----------
def _fake_costs(n, rng, noise=0.02, wrong_digit=None):
    """Koszty jak z modelu: prawdziwa cyfra tania, reszta droga; opcjonalnie podmiana cyfry."""
    out = {}
    for i in range(9):
        cm = np.full((6, 10), 0.3, np.float32) + rng.random((6, 10)).astype(np.float32) * noise
        for k, d in enumerate(D.digits_of(n + i, 6)):
            cm[k, d] = 0.05
        if wrong_digit is not None:
            k, good, bad = wrong_digit
            if D.digits_of(n + i, 6)[k] == good:
                cm[k, good], cm[k, bad] = 0.12, 0.06   # model "woli" złą cyfrę
        out[i] = cm
    return out


def test_decode_sequence_follows_pages_and_fixes_misread_block():
    rng = np.random.default_rng(0)
    truth = [160000 - 9 * 5 + 9 * k for k in range(20)]
    # strony 6-8: model woli "3" zamiast "6" na drugiej pozycji -> blok 13xxxx zamiast 16xxxx
    costs = [_fake_costs(n, rng, wrong_digit=(1, 6, 3) if 6 <= k <= 8 else None) for k, n in enumerate(truth)]
    costs[12] = {}            # strona bez widocznych numerów (np. zasłonięta ręką)
    seq = [s[0] for s in D.decode_sequence(costs)]
    assert seq[:12] == truth[:12]
    assert seq[12] == truth[11] + 9      # uzupełniona z poprzedniej strony
    assert seq[13:] == truth[13:]


def test_decode_sequence_allows_real_jump():
    rng = np.random.default_rng(1)
    truth = [150000 + 9 * k for k in range(8)] + [170000 + 9 * k for k in range(8)]
    seq = [s[0] for s in D.decode_sequence([_fake_costs(n, rng) for n in truth])]
    assert seq == truth


def test_transition_prefers_next_page():
    assert D.transition(100, 109) < D.transition(100, 100) < D.transition(100, 118) < D.transition(100, 5000)
    assert D.transition(100, 91) == D.transition(100, 109)        # nagranie od tyłu: tak samo naturalne


def test_decode_sequence_backwards_with_direction_changes():
    rng = np.random.default_rng(4)
    truth = [400000 - 9 * k for k in range(15)]                    # od tyłu
    truth += [truth[-1] + 9 * k for k in range(1, 6)]              # autor cofa (w przód)
    truth += [truth[-1] - 9 * k for k in range(1, 8)]              # i znów od tyłu
    costs = [_fake_costs(n, rng, wrong_digit=(2, 9, 8) if 5 <= k <= 6 else None) for k, n in enumerate(truth)]
    assert [s[0] for s in D.decode_sequence(costs)] == truth


# ---------- scalanie obserwacji ----------
def test_merge_observations_votes_by_confidence():
    a = np.zeros(15, np.int32); b = np.zeros(15, np.int32); b[0] = 3
    ca = np.full(15, 0.2, np.float32); cb = np.full(15, 0.9, np.float32)
    cls, conf = merge_observations([(a, ca), (b, cb), (np.full(15, UNKNOWN, np.int32), ca)])
    assert cls[0] == 3 and cls[1] == 0


# ---------- wyszukiwanie ----------
def test_search_ranking(tmp_path):
    db = tmp_path / "g.db"
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    rows = [(100, "S2PZZ2PR13A3WPP"), (101, "S2PZZ2PR13A3WP?"), (102, "S2PZZ2PR13A3WPC"),
            (103, "CCCCCCCCCCCCCCC"), (104, "S2PZZ2PR13A3WCC")]
    con.execute("INSERT INTO videos(id, path, name) VALUES(1, '/x/a.mp4', 'a.mp4')")
    con.executemany("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    [(g, c, "", 1, 1, 1, 1.0, 2.0, 60, 1, 0.1) for g, c in rows])
    con.commit(); con.close()
    con = sqlite3.connect(db)
    con.execute("INSERT INTO games VALUES(105, 'S2P????????????', '', 1, 1, 1, 1.0, 2.0, 60, 1, 0.1)")
    con.commit(); con.close()
    hits = search(db, parse_query("S2PZZ 2PR13 A3WPP"), max_mismatches=2)
    assert [(h.game, h.matches, h.mismatches, h.unknown) for h in hits] == [
        (100, 15, 0, 0), (101, 14, 0, 1), (102, 14, 1, 0), (104, 13, 2, 0)]
    # 14/15 z jedną różnicą przed 13/15 z dwoma '?'
    con = sqlite3.connect(db); con.execute("INSERT INTO games VALUES(106, 'S2PZZ2PR13A3W??', '', 1, 1, 1, 1.0, 2.0, 60, 1, 0.1)")
    con.commit(); con.close()
    order = [h.game for h in search(db, parse_query("S2PZZ 2PR13 A3WPP"), max_mismatches=2)]
    assert order.index(102) < order.index(106)
    assert hits[0].video == "a.mp4"
    # '?' w zapytaniu = dowolna figura
    hits = search(db, parse_query("S2PZZ 2PR13 A3W??"), max_mismatches=0)
    assert [h.game for h in hits] == [100, 101, 102, 104, 106]
    assert 105 in [h.game for h in search(db, parse_query("S2PZZ 2PR13 A3WPP"), max_mismatches=2, min_known=0)]


# ---------- prawdziwe strony z nagrania ----------
@pytest.fixture(scope="module")
def real():
    prof = Profile.load(ROOT / "profiles" / "zielona")
    sym = SymbolModel.load(prof.model_path("symbols.npz"))
    dig = D.DigitModel.load(prof.model_path("digits.npz"))
    exp = json.loads((DATA / "expected.json").read_text(encoding="utf-8"))
    pages = {}
    for name in exp["pages"]:
        img = cv2.imread(str(DATA / f"{name}.jpg"))
        mask = cv2.imread(str(DATA / f"{name}_mask.png"), cv2.IMREAD_GRAYSCALE)
        pages[name] = analyze_page(prof, sym, dig, Page(0.0, 0.0, img, mask, 1, 100))
    return exp, pages, dig


def test_real_page_numbers(real):
    exp, pages, dig = real
    for name, n in exp["pages"].items():
        r = pages[name]
        got = D.decode_sequence([r.digit_costs], dig.n_digits)[0][0]
        assert got == n, f"strona {name}: odczytano {got}, powinno być {n}"


def test_real_layout_symbols(real):
    exp, pages, _ = real
    r = pages["00300.400"]   # numery 155422..155430
    for game, codes in exp["layouts"].items():
        pos = int(game) - 155422
        assert codes_to_text(r.classes[pos]) == codes


def test_real_page_mostly_confident(real):
    _, pages, _ = real
    for r in pages.values():
        assert (r.classes >= 0).mean() > 0.9   # nieczytelne tylko pod odblaskiem/strzałkami


def _fake_costs_lengths(n, rng):
    """Jak model z hipotezami 5 i 6 cyfr: prawdziwa długość tania, druga droga."""
    out = {}
    for i in range(9):
        s = str(n + i)
        d = {}
        for L in (5, 6):
            cm = np.full((L, 10), 0.3, np.float32) + rng.random((L, 10)).astype(np.float32) * 0.02
            if L == len(s):
                for k, ch in enumerate(s):
                    cm[k, int(ch)] = 0.05
            else:
                cm += 0.5          # zła długość: tusz poza oknem / puste pole
            d[L] = cm
        out[i] = d
    return out


def test_decode_five_digit_numbers_and_boundary():
    rng = np.random.default_rng(3)
    truth = [99950 + 9 * k for k in range(12)]      # przejście 99999 -> 100000 w środku stron
    seq = [s[0] for s in D.decode_sequence([_fake_costs_lengths(n, rng) for n in truth])]
    assert seq == truth


# ---------- wybór maszyny ----------
def test_machine_from_filename_and_paths(monkeypatch):
    import argparse
    from hotfun.cli import machine_paths, machines
    assert {"zielona", "czerwona"} <= set(machines())
    a = argparse.Namespace(maszyna=None, profile=None, db=None)
    name, prof, db = machine_paths(a, "D:/nagrania/1-125000 czerwona.mp4")
    assert name == "czerwona" and prof.endswith("czerwona") and db == "gry_czerwona.db"
    with pytest.raises(ValueError):
        machine_paths(argparse.Namespace(maszyna="niebieska", profile=None, db=None))


def test_db_belongs_to_one_machine(tmp_path):
    from hotfun.cam.index import check_machine
    db = tmp_path / "g.db"
    check_machine(db, "zielona")
    check_machine(db, "zielona")          # ta sama maszyna: OK
    with pytest.raises(ValueError, match="należy do maszyny 'zielona'"):
        check_machine(db, "czerwona")



def test_drop_islands_removes_short_outliers_keeps_real_jumps():
    run1 = [100 + 9 * k for k in range(6)]
    run2 = [154 + 9 * k for k in range(6)]
    jump = [50000 + 9 * k for k in range(6)]               # prawdziwy skok: długi ciąg
    run3 = [51000 + 9 * k for k in range(6)]
    seq = run1 + [222220] + run2 + jump + [22214, 22223, 22232] + run3
    out = D.drop_islands(seq)
    dropped = [x for x, y in zip(seq, out) if y is None]
    assert dropped == [222220, 22214, 22223, 22232]
    assert [x for x in out if x is not None] == run1 + run2 + jump + run3


def test_merge_databases_from_another_pc(tmp_path):
    from hotfun.cam.index import check_machine, merge_databases, open_db

    def make(path, video, games):
        check_machine(path, "czerwona")
        db = open_db(path)
        vid = db.execute("INSERT INTO videos(path, name) VALUES(?, ?)", (video, Path(video).name)).lastrowid
        db.execute("INSERT INTO pages(id, video_id, t_start) VALUES(1, ?, 0)", (vid,))
        db.executemany("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       [(g, c, ",".join(["0.50"] * 15), vid, 1, 1, 1.0, 2.0, 30, 1, 0.1) for g, c in games])
        db.commit(); db.close()

    a, b = tmp_path / "pc1.db", tmp_path / "pc2.db"
    make(a, "C:/a/1-125000 czerwona.mp4", [(1, "WWWWWWWWWWWWWWW"), (125000, "CCCCCCCCCCCCCCC")])
    make(b, "D:/b/125000-250000 czerwona.mp4", [(125000, "CCCCCCCCCCCCCC?"), (250000, "SSSSSSSSSSSSSSS")])
    st = merge_databases(a, b)
    assert st == {"added": 1, "merged": 1, "total": 3}
    con = sqlite3.connect(a)
    assert con.execute("SELECT codes FROM games WHERE game=125000").fetchone()[0] == "CCCCCCCCCCCCCCC"
    assert con.execute("SELECT COUNT(*) FROM videos").fetchone()[0] == 2
    con.close()
    check_machine(tmp_path / "z.db", "zielona")
    with pytest.raises(ValueError):
        merge_databases(tmp_path / "z.db", a)      # innej maszyny nie wolno dołączyć


# ---------- maszyny z innym zestawem figur (Blazing) ----------
def test_machine_specific_symbol_codes():
    prof = Profile.load(ROOT / "profiles" / "blazing")
    codes = list(prof.symbols)
    assert codes == ["W", "C", "P", "S", "A", "K", "G", "7"]
    q = parse_query("WCPSA KG7?? ?????", codes)
    assert codes_to_text(q, codes) == "WCPSAKG7???????"
    with pytest.raises(ValueError):
        parse_query("WCPSA KG7D1 22222", codes)          # D, 1, 2 nie istnieją w Blazing
    m = SymbolModel.load(prof.model_path("symbols.npz"))
    assert m.codes == codes and m.row_weight > 0


def test_symbol_model_row_features():
    rng = np.random.default_rng(0)
    F = rng.random((60, 5)).astype(np.float32)
    rows = np.repeat([0, 1, 2], 20)
    y = np.array([0, 1] * 30)
    m = SymbolModel.fit(F, y, per_class=2, codes=["X", "Y"], rows=rows, row_weight=0.5)
    assert m.centroids.shape[1] == 5 + 3
    assert m.with_rows(F[:4], rows[:4]).shape == (4, 8)


# ---------- sieć figur (MLP), strażnik listka, wiele wzorców ----------
def test_mlp_symbol_model_roundtrip_and_leaf_guard(tmp_path):
    from hotfun.cam.mlp import MLP
    from hotfun.cam.symbols import cell_features, extra_features, leaf_score
    rng = np.random.default_rng(0)
    yellow = np.full((40, 40, 3), (40, 40, 40), np.uint8); cv2.circle(yellow, (20, 20), 13, (60, 220, 240), -1)
    leafy = yellow.copy(); cv2.circle(leafy, (29, 12), 4, (60, 200, 40), -1)          # zielony listek
    orange = np.full((40, 40, 3), (40, 40, 40), np.uint8); cv2.circle(orange, (20, 20), 13, (30, 120, 250), -1)
    crops = np.stack([yellow] * 30 + [orange] * 30).astype(np.uint8)
    crops = np.clip(crops.astype(int) + rng.integers(-6, 7, crops.shape), 0, 255).astype(np.uint8)
    y = np.array([CODES.index("C")] * 30 + [CODES.index("P")] * 30)
    X = np.hstack([cell_features(crops), extra_features(crops)])
    classes = np.array(sorted(set(y.tolist()))); mu, sd = X.mean(0), X.std(0) + 1e-6
    net = MLP(X.shape[1], 2).fit(((X - mu) / sd).astype(np.float32), np.searchsorted(classes, y), epochs=30)
    m = SymbolModel(np.zeros((1, 1), np.float32), np.zeros(1, np.int32), list(CODES), 0.0,
                    {"W1": net.W1, "b1": net.b1, "W2": net.W2, "b2": net.b2, "mu": mu.astype(np.float32),
                     "sd": sd.astype(np.float32), "classes": classes.astype(np.int32),
                     "leaf_guard": np.array([CODES.index("C"), 0.01], np.float32)})
    m.save(tmp_path / "s.npz"); m2 = SymbolModel.load(tmp_path / "s.npz")
    cls, conf = m2.classify(np.stack([yellow, orange]))
    assert [CODES[c] for c in cls] == ["C", "P"] and conf.min() > 0.5
    assert leaf_score(leafy) >= 0.01 > leaf_score(yellow)
    cls, conf = m2.classify(np.stack([leafy]))
    assert not (CODES[cls[0]] == "C" and conf[0] > 0)        # „cytryna z listkiem” nigdy nie jest pewna


def test_red_profile_has_two_views():
    from hotfun.cam.align import Aligner
    prof = Profile.load(ROOT / "profiles" / "czerwona")
    assert len(prof.references) == 2
    al = Aligner(prof)
    assert len(al.refs) == 2 and all(len(r[0]) > 200 for r in al.refs)
    H, inl = al.align(prof.extra_refs[0][0])                 # drugi wzorzec dopasowuje się sam do siebie
    assert H is not None and inl > 200 and al.cur == 1



def test_range_from_name_and_bounded_decoding():
    assert D.range_from_name("400-250 czerwona.mp4") == (247000, 403000)
    assert D.range_from_name("C:/x/1-125000 czerwona.mp4") == (1, 127499)
    assert D.range_from_name("465-460 czerwona.mp4") == (458000, 467000)
    assert D.range_from_name("film.mp4") is None
    rng = np.random.default_rng(6)
    truth = [124000 - 9 * k for k in range(12)]
    # model "woli" 3 zamiast 2 na drugiej pozycji -> bez zakresu dryf do 134xxx
    costs = [_fake_costs(n, rng, wrong_digit=(1, 2, 3)) for n in truth]
    free = [s[0] for s in D.decode_sequence(costs)]
    bounded = [s[0] for s in D.decode_sequence(costs, bounds=D.range_from_name("1-125000 czerwona.mp4"))]
    assert bounded == truth and free != truth


def test_repair_shifts_misread_block_using_symbols():
    from hotfun.cam.repair import repair
    rng = np.random.default_rng(8)
    true_layouts = {}
    def layout(g):
        if g not in true_layouts:
            true_layouts[g] = rng.integers(0, 12, 15)
        return true_layouts[g]
    truth = [300000 - 9 * k for k in range(400)]                       # nagranie od tyłu
    truth += [truth[-1] + 9 * k for k in range(1, 150)]                # autor cofa (te same gry jeszcze raz)
    truth += [truth[-1] - 9 * k for k in range(1, 300)]
    classes = [np.stack([layout(b + i) for i in range(9)]) for b in truth]
    read = list(truth)
    for k in range(600, 680):                                          # blok odczytany z błędem cyfry (+3000)
        read[k] = truth[k] + 3000
    fixed, notes = repair(read, classes)
    assert fixed == truth, notes
    assert any("+" in n or "-" in n for n in notes)


def test_repair_pages_fixes_single_shifted_page():
    from hotfun.cam.repair import repair_pages
    rng = np.random.default_rng(9)
    lay = {}
    def L(g):
        if g not in lay: lay[g] = rng.integers(0, 12, 15)
        return lay[g]
    truth = [500 + 9 * k for k in range(60)] + [500 + 9 * k for k in range(59, -1, -1)]   # przód, potem cofanie
    classes = [np.stack([L(b + i) for i in range(9)]) for b in truth]
    read = list(truth); read[30] += 9; read[90] -= 18                                       # dwie strony przesunięte
    fixed, notes = repair_pages(read, classes)
    assert fixed == truth, notes


# ---------- ciąg kolejnych układów ----------
def test_search_sequence_finds_consecutive_games(tmp_path):
    from hotfun.cam.index import search_sequence
    rng = np.random.default_rng(12)
    db = tmp_path / "g.db"
    con = sqlite3.connect(db); con.executescript(SCHEMA)
    con.execute("INSERT INTO videos(id, path, name) VALUES(1, '/x/a.mp4', 'a.mp4')")
    lay = {g: "".join(rng.choice(list("WCPSAZD123J"), 15)) for g in range(1000, 1400)}
    lay[1201] = lay[1300]                        # prawie identyczny pojedynczy układ w innym miejscu
    con.executemany("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    [(g, c, "", 1, 1, 1, 1.0, 2.0, 60, 1, 0.1) for g, c in lay.items()])
    con.commit(); con.close()
    qs = [parse_query(lay[g]) for g in (1300, 1301, 1302, 1303)]
    qs[0][3] = (qs[0][3] + 1) % 12               # błąd odczytu w pierwszym układzie
    qs[2][:3] = UNKNOWN                          # nieczytelne pola
    hits = search_sequence(db, qs)
    assert hits[0].first_game == 1300 and hits[0].mismatches == 1
    back = search_sequence(db, [parse_query(lay[g]) for g in (1303, 1302, 1301)], directions=(-1,))
    assert back[0].first_game == 1303


def test_robak_column_rule():
    prof = Profile.load(ROOT / "profiles" / "czerwona")
    assert prof.raw["symbol_columns"] == {"R": [2]}
    m = SymbolModel.load(prof.model_path("symbols.npz"))
    crop = prof.cell_crops(cv2.imread(str(DATA / "00300.400.jpg")))[0, 2]   # dowolna komórka
    crops = np.stack([crop] * 5)
    cls, _ = m.classify(crops, None, np.arange(5), {"R": [2]})
    assert all(c != CODES.index("R") for k, c in enumerate(cls) if k != 2)


# ---------- dogłębne skanowanie luk ----------
def test_find_gaps_and_windows(tmp_path):
    from hotfun.cam.gaps import _merge_windows, find_gaps
    db = tmp_path / "g.db"
    con = sqlite3.connect(db); con.executescript(SCHEMA)
    con.execute("INSERT INTO videos(id, path, name, game_min, game_max) VALUES(1, '/x/a.mp4', 'a.mp4', 100, 199)")
    con.execute("INSERT INTO videos(id, path, name, game_min, game_max) VALUES(2, '/x/b.mp4', 'b.mp4', 200, 299)")
    games = [g for g in range(100, 200) if not (127 <= g <= 135 or 160 <= g <= 177)]
    rows = [(g, "W" * 15, "", 1, 1, 1, g / 10, g / 10 + 0.1, g * 3, 1, 0.1) for g in games]
    rows[-1] = (199, "W" * 15, "", 1, 1, 1, 500.0, 500.1, 1, 1, 0.1)   # sąsiad daleko w czasie: pominięty
    con.executemany("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit(); con.close()
    gl = find_gaps(db, "a.mp4")
    assert [(lo, hi) for lo, hi, _, _ in gl] == [(127, 135), (160, 177)]
    lo, hi, t0, t1 = gl[0]
    assert t0 < 12.6 and t1 > 13.6
    assert find_gaps(db, "b.mp4") == []
    w = _merge_windows([(1, 9, 0.0, 5.0), (19, 27, 6.0, 9.0), (40, 48, 30.0, 31.0)])
    assert len(w) == 2 and w[0][2] == [(1, 9), (19, 27)]


# ---------- budowa bębnów ----------
def _strips(rng, n=30):
    return ["".join(rng.choice(list("WCPSAZD123J"), n)) for _ in range(5)]


def _layout(strips, stops):
    rows = []
    for k in range(3):
        rows.append("".join(s[(p + k) % len(s)] for s, p in zip(strips, stops)))
    return "".join(rows)


def test_reels_learn_and_correct():
    from hotfun.cam.reels import ReelChecker, learn_triplets
    rng = np.random.default_rng(4)
    strips = _strips(rng)
    lays = [_layout(strips, rng.integers(0, 30, 5)) for _ in range(30000)]
    noisy = []
    for lay in lays:                       # 1% pól błędnych
        lay = list(lay)
        for i in np.where(rng.random(15) < 0.01)[0]:
            lay[i] = rng.choice(list("WCPSAZD123J"))
        noisy.append("".join(lay))
    trip = learn_triplets(noisy)
    true = [sorted({s[(p) % 30] + s[(p + 1) % 30] + s[(p + 2) % 30] for p in range(30)}) for s in strips]
    assert trip == true
    rc = ReelChecker(trip, CODES)
    good = _layout(strips, [3, 7, 11, 0, 25])
    cls = parse_query(good)
    bad = cls.copy(); conf = np.ones(15, np.float32)
    k = 5 + 2                              # środek 3. bębna
    alt = [c for c in range(11) if c != bad[k]]
    # zamień na figurę, która daje niemożliwą trójkę
    for c in alt:
        bad[k] = c
        if not rc.column_ok(2, bad[[2, 7, 12]]):
            break
    conf[k] = 0.5
    fixed, _, n = rc.correct(bad, conf)
    assert n >= 1
    assert fixed[k] == cls[k] or fixed[k] == UNKNOWN          # poprawka albo uczciwe '?'
    assert all(fixed[i] == cls[i] for i in range(15) if i != k)
    unk = cls.copy(); unk[[0, 5]] = UNKNOWN                   # dwa pola '?' w 1. kolumnie
    filled, _, _ = rc.correct(unk, np.ones(15, np.float32))
    assert all(filled[i] in (cls[i], UNKNOWN) for i in range(15))
    page = np.stack([parse_query(_layout(strips, rng.integers(0, 30, 5))) for _ in range(9)])
    assert rc.page_bad_fraction(page) == 0.0
    garbage = np.stack([parse_query("".join(rng.choice(list("WCPSAZD123J"), 15))) for _ in range(9)])
    assert rc.page_bad_fraction(garbage) > 0.5


def test_repair_shifts_misread_block_into_gap():
    from hotfun.cam.repair import repair
    rng = np.random.default_rng(9)
    lay = {}
    def page(base):
        return np.stack([lay.setdefault(base + i, rng.integers(0, 11, 15)) for i in range(9)])
    true = list(range(270000, 266000, -9)) + list(range(259000, 258400, -9)) \
        + list(range(258337, 256900, -9)) + list(range(256855, 255000, -9))
    read = [b + 10000 if 256900 <= b <= 258337 else b for b in true]      # blok z pomyloną cyfrą
    # na styku bloków brakuje kilku stron (jak w prawdziwym nagraniu)
    classes = [page(b) for b in true]
    fixed, notes = repair(read, classes)
    assert any("przesunięty o -10000" in n for n in notes), notes
    assert fixed == true


def test_reels_explain_hits():
    from hotfun.cam.reels import explain, invalid_columns
    rng = np.random.default_rng(2)
    strips = _strips(rng)
    trip = [sorted({s[p % 30] + s[(p + 1) % 30] + s[(p + 2) % 30] for p in range(30)}) for s in strips]
    a = _layout(strips, [1, 2, 3, 4, 5])
    b = _layout(strips, [1, 2, 3, 4, 17])                    # inna pozycja 5. bębna
    assert explain(a, a, trip) == "identyczny"
    if a != b:
        assert explain(a, b, trip).startswith("INNA GRA") and "5" in explain(a, b, trip)
    assert invalid_columns(a, trip) == []
    bad = list(a)
    for c in "WCPSAZD123J":                                   # zepsuj środek 3. bębna
        bad[7] = c
        if invalid_columns("".join(bad), trip) == [2]:
            break
    assert invalid_columns("".join(bad), trip) == [2]
    assert explain(a, "".join(bad), trip).startswith("możliwy błąd odczytu")
