"""Dogłębne skanowanie luk: ponowna analiza KAŻDEJ klatki tam, gdzie w bazie brakuje numerów gier.

Główne indeksowanie próbkuje film (np. 15 kl/s), a przy bardzo szybkim przewijaniu strona trwa
2-4 klatki, więc pojedyncze strony mogą przepaść. Dla każdej luki znamy czas sąsiednich gier na
nagraniu, więc ten krótki fragment analizujemy klatka po klatce, z łagodniejszymi progami.

Ultra precyzja: stronę przyjmujemy tylko, gdy
  * jej numery odczytane SAMODZIELNIE (bez ciągłości) dają numer strony pasujący do luki, oraz
  * gry, które ta strona dzieli z grami już zapisanymi w bazie, mają zgodne figury.
Uzupełniane są wyłącznie brakujące numery; istniejące gry nie są zmieniane.
"""
from __future__ import annotations

import dataclasses
import sqlite3
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from ..video import probe
from .digits import _evidence_candidates, emission
from .index import BAD_PAGE_FRACTION, _worker_state, analyze_page, db_codes, default_workers, merge_observations
from .symbols import codes_to_text

MAX_WINDOW_S = 60.0     # dłuższy fragment między sąsiadami luki = autor nagrania przewinął gdzie indziej
MARGIN_S = 0.6


def find_gaps(db_path: str | Path, video_name: str, max_window: float = MAX_WINDOW_S) -> list[tuple]:
    """Luki w numeracji jednego pliku: [(pierwsza brakująca, ostatnia brakująca, t0, t1)]."""
    db = sqlite3.connect(str(db_path))
    vid = db.execute("SELECT id FROM videos WHERE name=?", (video_name,)).fetchone()
    if not vid:
        db.close()
        return []
    rows = db.execute("SELECT game, video_id, t_start, t_end FROM games WHERE game BETWEEN "
                      "(SELECT game_min FROM videos WHERE id=?) AND (SELECT game_max FROM videos WHERE id=?) "
                      "ORDER BY game", (vid[0], vid[0])).fetchall()
    db.close()
    out = []
    for a, b in zip(rows, rows[1:]):
        if b[0] - a[0] <= 1 or a[1] != vid[0] or b[1] != vid[0]:
            continue
        t0, t1 = min(a[2], b[2]) - MARGIN_S, max(a[3], b[3]) + MARGIN_S
        if t1 - t0 <= max_window:
            out.append((a[0] + 1, b[0] - 1, max(0.0, t0), t1))
    return out


def _merge_windows(gaps: list[tuple], join_s: float = 2.0) -> list[tuple]:
    """Łączy luki, których fragmenty nagrania nachodzą na siebie (jeden przebieg dekodera)."""
    gaps = sorted(gaps, key=lambda g: g[2])
    out: list[list] = []
    for lo, hi, t0, t1 in gaps:
        if out and t0 <= out[-1][1] + join_s:
            out[-1][1] = max(out[-1][1], t1)
            out[-1][2].append((lo, hi))
        else:
            out.append([t0, t1, [(lo, hi)]])
    return [(t0, t1, runs) for t0, t1, runs in out]


def _scan(video: str, profile_dir: str, t0: float, t1: float, runs: list[tuple], known: dict) -> list[tuple]:
    """Analiza każdej klatki fragmentu; zwraca przyjęte strony [(numer strony, klasy, pewności, t0, t1, koszt)]."""
    prof, sym, dig, al = _worker_state(profile_dir)
    from .pages import PageExtractor
    fps = probe(video).fps
    # każda klatka, strona już z 1 klatki, ekran może być nieco mniejszy (numery i tak są weryfikowane)
    raw = dict(prof.raw, min_screen_scale=float(prof.raw.get("gap_min_screen_scale", 0.45)))
    p2 = dataclasses.replace(prof, sample_fps=float(fps), min_page_samples=1, raw=raw)
    pe = PageExtractor(p2, al)
    pe.decoder_threads = 1
    n_len = max(prof.number_lengths)
    alphabet = sym.codes
    lut = {c: k for k, c in enumerate(alphabet)}
    reel = None
    if prof.raw.get("reel_triplets"):
        from .reels import ReelChecker
        reel = ReelChecker(prof.raw["reel_triplets"], alphabet)
    out = []
    for page in pe.iter_pages(video, t0, t1 - t0):
        r = analyze_page(prof, sym, dig, page)
        if reel is not None and reel.page_bad_fraction(r.classes) >= BAD_PAGE_FRACTION:
            continue                          # zły kadr: kolumny niezgodne z bębnami
        if len(r.digit_costs) < 3:          # za mało czytelnych numerów, by pewnie ustalić stronę
            continue
        ev = _evidence_candidates(r.digit_costs, n_len, 8)
        if not ev:
            continue
        base = ev[0]
        if not any(lo - 8 <= base <= hi for lo, hi in runs):
            continue
        cost = emission(r.digit_costs, base, n_len)
        # kontrola figur: gry tej strony, które już są w bazie, muszą się zgadzać
        agree = conflict = 0
        for i in range(9):
            k = known.get(base + i)
            if k is None:
                continue
            ref = np.array([lut.get(ch, -1) for ch in k])
            m = (ref >= 0) & (r.classes[i] >= 0)
            agree += int((ref[m] == r.classes[i][m]).sum())
            conflict += int((ref[m] != r.classes[i][m]).sum())
        if conflict > max(2, 0.1 * (agree + conflict)):
            continue
        out.append((base, r.classes, r.conf, page.t_start, page.t_end, cost))
    return out


def fill_gaps(db_path: str | Path, videos: list[str], profile_dir: str, workers: int | None = None,
              report=print) -> dict:
    """Skanuje luki wszystkich podanych plików i dopisuje odnalezione gry do bazy."""
    workers = workers or default_workers()
    alphabet = db_codes(db_path)
    jobs = []
    for v in videos:
        info = probe(v)
        gaps = find_gaps(db_path, Path(v).name)
        miss = sum(hi - lo + 1 for lo, hi, _, _ in gaps)
        report(f"{Path(v).name}: luk {len(gaps)}, brakujących gier {miss}")
        db = sqlite3.connect(str(db_path))
        for t0, t1, runs in _merge_windows(gaps):
            lo = min(r[0] for r in runs) - 9
            hi = max(r[1] for r in runs) + 9
            known = {g: c for g, c in db.execute("SELECT game, codes FROM games WHERE game BETWEEN ? AND ?", (lo, hi))}
            jobs.append((v, t0, min(t1, info.duration), runs, known, info.fps))
        db.close()
    found: dict[int, dict] = {}
    t_start = time.time()
    done = 0
    total_s = sum(j[2] - j[1] for j in jobs) or 1.0
    scanned = 0.0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_scan, v, profile_dir, t0, t1, runs, known): (v, t0, t1, runs, fps)
                for v, t0, t1, runs, known, fps in jobs}
        for f in as_completed(futs):
            v, t0, t1, runs, fps = futs[f]
            done += 1
            scanned += t1 - t0
            missing = {g for lo, hi in runs for g in range(lo, hi + 1)}
            for base, cls, conf, ps, pe_, cost in f.result():
                for i in range(9):
                    g = base + i
                    if g not in missing:
                        continue
                    d = found.setdefault(g, {"obs": [], "loc": None, "cost": 9.0, "video": v, "fps": fps})
                    d["obs"].append((cls[i], conf[i]))
                    if cost < d["cost"]:
                        d["cost"], d["loc"], d["video"] = cost, (ps, pe_, i + 1), v
            if done % 20 == 0 or done == len(jobs):
                el = time.time() - t_start
                report(f"  luki: {done}/{len(jobs)} ({100 * scanned / total_s:.0f}% nagrania), "
                       f"odnalezionych gier {len(found)}, {el / 60:.1f} min")
    db = sqlite3.connect(str(db_path))
    vids = {name: i for i, name in db.execute("SELECT id, name FROM videos")}
    from .profile import Profile
    trip = Profile.load(profile_dir).raw.get("reel_triplets")
    reel = None
    if trip:
        from .reels import ReelChecker
        reel = ReelChecker(trip, alphabet)
    rows = []
    for g, d in sorted(found.items()):
        cls, conf = merge_observations(d["obs"], len(alphabet))
        if reel is not None:
            cls, conf, _ = reel.correct(cls, conf)
        ps, pe_, pos = d["loc"]
        rows.append((g, codes_to_text(cls, alphabet), ",".join(f"{c:.2f}" for c in conf),
                     vids.get(Path(d["video"]).name), None, pos, ps, pe_, int(round(ps * d["fps"])),
                     len(d["obs"]), float(d["cost"])))
    db.executemany("INSERT OR IGNORE INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    total = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    db.close()
    return {"windows": len(jobs), "filled": len(rows), "db_games_total": total,
            "seconds": round(time.time() - t_start, 1)}
