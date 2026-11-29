"""Indeksowanie nagrania z telefonu: strony -> gry (numer gry, 15 figur, czas)."""
from __future__ import annotations

import multiprocessing
import os
import sqlite3
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from ..video import probe
from .digits import DigitModel, decode_sequence, digit_variants
from .pages import PageExtractor
from .profile import Profile
from .symbols import CODES, UNKNOWN, SymbolModel, cell_feature, codes_to_text

MIN_CONF = 0.08   # poniżej tej pewności figura jest traktowana jako nieczytelna


@dataclass
class PageResult:
    t_start: float
    t_end: float
    n_frames: int
    inliers: int
    classes: np.ndarray      # (9, 15) int, -1 = nieczytelne/poza kadrem
    conf: np.ndarray         # (9, 15) float
    digit_costs: dict        # {pozycja: (6, 10)}


def analyze_page(prof: Profile, sym: SymbolModel, dig: DigitModel, page) -> PageResult:
    crops = prof.cell_crops(page.image)
    valid = prof.cell_valid(page.valid)
    feats = np.array([cell_feature(crops[i, j]) for i in range(9) for j in range(15)])
    cls, conf = sym.predict(feats)
    cls, conf = cls.reshape(9, 15), conf.reshape(9, 15)
    cls = np.where(valid & (conf >= MIN_CONF), cls, UNKNOWN)
    costs = {}
    vmask = cv2.merge([page.valid] * 3)
    for i, (c, m) in enumerate(zip(prof.number_crops(page.image), prof.number_crops(vmask))):
        if m.size and (m[..., 0] > 0).mean() > 0.95:
            v = digit_variants(c, dig.n_digits)
            if v is not None:
                costs[i] = dig.cost(v)
    return PageResult(page.t_start, page.t_end, page.n_frames, page.inliers, cls, conf, costs)


def _segment(path: str, profile_dir: str, start: float, duration: float, keep_until: float,
             pages_dir: str | None) -> list[PageResult]:
    prof = Profile.load(profile_dir)
    sym = SymbolModel.load(prof.model_path("symbols.npz"))
    dig = DigitModel.load(prof.model_path("digits.npz"))
    out = []
    for page in PageExtractor(prof).iter_pages(path, start, duration):
        if page.t_start >= keep_until:     # strona zaczyna się w zakładce: należy do następnego odcinka
            break
        out.append(analyze_page(prof, sym, dig, page))
        if pages_dir:
            cv2.imwrite(os.path.join(pages_dir, f"{page.t_start:010.3f}.jpg"), page.image,
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out


SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE pages(id INTEGER PRIMARY KEY, t_start REAL, t_end REAL, frame INTEGER, base INTEGER,
                   digit_cost REAL, n_frames INTEGER, inliers INTEGER, codes TEXT);
CREATE TABLE games(game INTEGER PRIMARY KEY, codes TEXT, conf TEXT, page INTEGER, position INTEGER,
                   t_start REAL, t_end REAL, frame INTEGER, n_obs INTEGER, digit_cost REAL);
"""


def merge_observations(obs: list[tuple[np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray]:
    """Kilka obserwacji tej samej gry -> głosowanie ważone pewnością dla każdej komórki."""
    n_cls = len(CODES)
    score = np.zeros((15, n_cls), np.float32)
    for cls, conf in obs:
        for j in range(15):
            if cls[j] >= 0:
                score[j, cls[j]] += conf[j]
    best = score.argmax(1)
    tot = score.sum(1)
    out_cls = np.where(tot > 0, best, UNKNOWN).astype(np.int32)
    out_conf = np.where(tot > 0, score.max(1) / np.maximum(tot, 1e-9) * (score.max(1) / len(obs)), 0)
    return out_cls, out_conf.astype(np.float32)


def index_video(path: str, profile_dir: str, db_path: str | Path, workers: int | None = None,
                segment_s: float = 120.0, pages_dir: str | None = None,
                progress: Callable[[int, int, float], None] | None = None) -> dict:
    info = probe(path)
    prof = Profile.load(profile_dir)
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    if pages_dir:
        os.makedirs(pages_dir, exist_ok=True)
    overlap = 3.0
    starts = list(np.arange(0.0, info.duration, segment_s))
    jobs = [(float(s), float(min(segment_s + overlap, info.duration - s)), float(s + segment_s)) for s in starts]
    t0 = time.time()
    results: list[list[PageResult] | None] = [None] * len(jobs)
    if workers == 1:
        for i, (s, d, k) in enumerate(jobs):
            results[i] = _segment(path, str(profile_dir), s, d, k, pages_dir)
            if progress:
                progress(i + 1, len(jobs), time.time() - t0)
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
            futs = {ex.submit(_segment, path, str(profile_dir), s, d, k, pages_dir): i for i, (s, d, k) in enumerate(jobs)}
            for n, f in enumerate(as_completed(futs), 1):
                results[futs[f]] = f.result()
                if progress:
                    progress(n, len(jobs), time.time() - t0)
    pages = [p for r in results for p in r]
    pages.sort(key=lambda p: p.t_start)

    # numery gier: dekodowanie całej sekwencji stron naraz
    dig = DigitModel.load(prof.model_path("digits.npz"))
    seq = decode_sequence([p.digit_costs for p in pages], dig.n_digits)

    games: dict[int, dict] = {}
    for pid, (p, (base, cost)) in enumerate(zip(pages, seq), 1):
        if base is None:
            continue
        for i in range(9):
            g = games.setdefault(base + i, {"obs": [], "first": None, "cost": 9.0})
            g["obs"].append((p.classes[i], p.conf[i]))
            if g["first"] is None or cost < g["cost"]:
                g["first"] = (pid, i + 1, p.t_start, p.t_end)
                g["cost"] = cost

    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    db = sqlite3.connect(str(db_path))
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO pages VALUES(?,?,?,?,?,?,?,?,?)", [
        (pid, p.t_start, p.t_end, int(round(p.t_start * info.fps)), b, float(c), p.n_frames, p.inliers,
         "|".join(codes_to_text(p.classes[i]) for i in range(9)))
        for pid, (p, (b, c)) in enumerate(zip(pages, seq), 1)])
    rows = []
    for gnum, g in sorted(games.items()):
        cls, conf = merge_observations(g["obs"])
        pid, pos, ts, te = g["first"]
        rows.append((gnum, codes_to_text(cls), ",".join(f"{c:.2f}" for c in conf), pid, pos, ts, te,
                     int(round(ts * info.fps)), len(g["obs"]), float(g["cost"])))
    db.executemany("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?)", rows)
    stats = {"mode": "camera", "video": str(Path(path).resolve()), "duration": info.duration, "fps": info.fps,
             "profile": str(Path(profile_dir).resolve()), "n_pages": len(pages), "n_games": len(rows),
             "game_min": min(games) if games else None, "game_max": max(games) if games else None,
             "indexed_at": datetime.now().isoformat(timespec="seconds"), "index_seconds": round(time.time() - t0, 1)}
    import json
    db.executemany("INSERT INTO meta VALUES(?,?)", [(k, json.dumps(v)) for k, v in stats.items()])
    db.commit()
    db.close()
    return stats


# ----------------------------------------------------------------------------- wyszukiwanie
@dataclass
class GameHit:
    game: int
    codes: str
    matches: int
    mismatches: int
    unknown: int
    page: int
    position: int
    t_start: float
    frame: int
    n_obs: int


def search(db_path: str | Path, query: np.ndarray, limit: int = 20, max_mismatches: int = 3) -> list[GameHit]:
    """Ranking gier: najpierw najmniej niezgodnych figur, potem najwięcej zgodnych.
    Figura nieczytelna w nagraniu (?) ani w zapytaniu (?) nie liczy się jako niezgodna."""
    db = sqlite3.connect(str(db_path))
    rows = db.execute("SELECT game, codes, page, position, t_start, frame, n_obs FROM games").fetchall()
    db.close()
    if not rows:
        return []
    lut = {c: k for k, c in enumerate(CODES)}
    arr = np.array([[lut.get(ch, UNKNOWN) for ch in r[1]] for r in rows], np.int32)
    q = np.asarray(query, np.int32)[None, :]
    known = (arr >= 0) & (q >= 0)
    match = ((arr == q) & known).sum(1)
    mism = ((arr != q) & known).sum(1)
    unk = 15 - known.sum(1)
    order = np.lexsort((-match, mism))
    hits = []
    for k in order:
        if mism[k] > max_mismatches or len(hits) >= limit:
            break
        r = rows[k]
        hits.append(GameHit(r[0], r[1], int(match[k]), int(mism[k]), int(unk[k]), r[2], r[3], r[4], r[5], r[6]))
    return hits


def game_info(db_path: str | Path, game: int) -> tuple | None:
    db = sqlite3.connect(str(db_path))
    r = db.execute("SELECT game, codes, page, position, t_start, t_end, frame, n_obs, digit_cost FROM games WHERE game=?",
                   (game,)).fetchone()
    db.close()
    return r
