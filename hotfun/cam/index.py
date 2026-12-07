"""Indeksowanie nagrania z telefonu: strony -> gry (numer gry, 15 figur, czas)."""
from __future__ import annotations

import multiprocessing
import os
import sqlite3
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from ..video import probe
from .digits import DigitModel, decode_sequence, drop_islands, number_costs, range_from_name
from .pages import PageExtractor
from .profile import Profile
from .symbols import CODES, UNKNOWN, SymbolModel, cell_features, codes_to_text

MIN_CONF = 0.08
BAD_PAGE_FRACTION = 0.3   # strona z >= 30% kolumn niezgodnych z bębnami jest pomijana   # poniżej tej pewności figura jest traktowana jako nieczytelna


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
    rows = np.repeat(np.arange(9) // 3, 15)            # rząd układów każdej komórki
    cols = np.tile(np.arange(15) % 5, 9)               # kolumna (bęben) każdej komórki
    rules = prof.raw.get("symbol_columns")              # np. {"R": [2]}: robak tylko na 3. bębnie
    cls, conf = sym.classify(crops.reshape(-1, *crops.shape[2:]), rows, cols, rules)
    cls, conf = cls.reshape(9, 15), conf.reshape(9, 15)
    th = float(prof.raw.get("min_symbol_conf", MIN_CONF))
    retry = int(prof.raw.get("retry_shift", 0))
    if retry:
        # niepewna figura: ponowna próba w lekko przesuniętych wycinkach (dopasowanie ekranu bywa
        # niedokładne o kilka px przy krawędziach kadru, a wtedy wycinek ucina figurę)
        no_retry = {tuple(x) for x in prof.raw.get("no_retry_cells", [])}   # np. pod strzałkami < >
        cand = [(i, j) for i in range(9) for j in range(15)
                if valid[i, j] and conf[i, j] < th and cls[i, j] >= 0 and (i, j % 5) not in no_retry]
        if cand:
            s = prof.cell_size // 2
            offs = [(dx, dy) for dy in (-retry, 0, retry) for dx in (-retry, 0, retry) if dx or dy]
            H, W = page.image.shape[:2]
            batch, where = [], []
            for i, j in cand:
                x, y = prof.cells[i, j]
                for dx, dy in offs:
                    x0, y0 = int(round(x + dx)) - s, int(round(y + dy)) - s
                    if 0 <= x0 and 0 <= y0 and x0 + 2 * s <= W and y0 + 2 * s <= H:
                        batch.append(page.image[y0:y0 + 2 * s, x0:x0 + 2 * s]); where.append((i, j))
            if batch:
                c2, f2 = sym.classify(np.stack(batch), np.array([i // 3 for i, _ in where]),
                                      np.array([j % 5 for _, j in where]), rules)
                votes: dict = {}
                for (i, j), cc, ff in zip(where, c2, f2):
                    if cc == cls[i, j] and ff >= th:
                        votes[(i, j)] = votes.get((i, j), 0) + 1
                # przyjmij tylko, gdy >= 5 z 8 przesunięć pewnie potwierdza PIERWOTNE wskazanie modelu
                for (i, j), n in votes.items():
                    if n >= 5:
                        conf[i, j] = th
    cls = np.where(valid & (conf >= th), cls, UNKNOWN)
    costs = {}
    vmask = cv2.merge([page.valid] * 3)
    for i, (c, m) in enumerate(zip(prof.number_crops(page.image), prof.number_crops(vmask))):
        if m.size and (m[..., 0] > 0).mean() > 0.9:
            nc = number_costs(dig, c, prof.number_lengths, prof.raw.get("number_band"))
            if nc:
                costs[i] = nc
    return PageResult(page.t_start, page.t_end, page.n_frames, page.inliers, cls, conf, costs)


_WORKER: dict = {}
WORKER_RAM_MB = 250     # pamięć jednego procesu roboczego (zmierzone ~200 MB + zapas)


def free_ram_mb() -> int | None:
    """Wolna pamięć RAM w MB (Windows/Linux) albo None, gdy nie da się odczytać."""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return int(m.ullAvailPhys // 2 ** 20)
        return int(os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // 2 ** 20)
    except Exception:
        return None


def default_workers() -> int:
    """1,5 x liczba wątków CPU (dekoder ffmpeg i obliczenia nakładają się w czasie, więc nieco
    więcej procesów niż wątków daje ~95% zajętości procesora), ale nie więcej, niż zmieści RAM."""
    cpu = os.cpu_count() or 2
    n = max(1, int(round(cpu * 1.5)))
    ram = free_ram_mb()
    if ram is not None:
        n = min(n, max(1, (ram - 800) // WORKER_RAM_MB))
    return int(n)


def _boost_priority() -> None:
    """Priorytet "powyżej normalnego" dla procesu roboczego i jego ffmpeg (Windows)."""
    from .. import video as _video
    _video.HIGH_PRIORITY = True
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00008000)   # ABOVE_NORMAL_PRIORITY_CLASS
        except Exception:
            pass


def _worker_state(profile_dir: str):
    """Profil, modele i wzorzec SIFT ładowane RAZ na proces (a nie na każdy odcinek)."""
    st = _WORKER.get(profile_dir)
    if st is None:
        cv2.setNumThreads(1)          # jeden wątek na proces: procesów jest tyle, ile wątków CPU
        _boost_priority()
        prof = Profile.load(profile_dir)
        from .align import Aligner
        st = (prof, SymbolModel.load(prof.model_path("symbols.npz")), DigitModel.load(prof.model_path("digits.npz")),
              Aligner(prof))
        _WORKER[profile_dir] = st
    return st


def _segment(path: str, profile_dir: str, start: float, duration: float, keep_until: float,
             pages_dir: str | None, seg_id: int = 0, queue=None) -> list[PageResult]:
    """Jeden odcinek nagrania w osobnym procesie. Postęp (co ~0,5 s) trafia do `queue`."""
    prof, sym, dig, aligner = _worker_state(profile_dir)
    out = []
    ex = PageExtractor(prof, aligner)
    ex.decoder_threads = 1
    seg_len = min(keep_until - start, duration)
    last_sent = 0.0
    beat = {"t": 0.0}

    def heartbeat(t: float) -> None:      # postęp co ~0,5 s, nawet gdy nie powstają strony
        if queue is not None and time.time() - beat["t"] > 0.5:
            beat["t"] = time.time()
            queue.put({"type": "segment", "seg": seg_id, "done_s": min(max(t - start, 0.0), seg_len),
                       "pages": len(out), "last_game": None, "samples": ex.n_samples, "noscreen": ex.n_noscreen})

    ex.on_sample = heartbeat
    for page in ex.iter_pages(path, start, duration):
        if page.t_start >= keep_until:     # strona zaczyna się w zakładce: należy do następnego odcinka
            break
        r = analyze_page(prof, sym, dig, page)
        out.append(r)
        if pages_dir:
            cv2.imwrite(os.path.join(pages_dir, f"{page.t_start:010.3f}.jpg"), page.image,
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
            cv2.imwrite(os.path.join(pages_dir, f"{page.t_start:010.3f}_mask.png"), page.valid)
        if queue is not None and time.time() - last_sent > 0.5:
            last_sent = time.time()
            game = decode_sequence([r.digit_costs], max(prof.number_lengths))[0][0] if r.digit_costs else None
            queue.put({"type": "segment", "seg": seg_id, "done_s": min(page.t_end - start, seg_len),
                       "pages": len(out), "last_game": game, "samples": ex.n_samples, "noscreen": ex.n_noscreen})
    if queue is not None:
        queue.put({"type": "segment", "seg": seg_id, "done_s": seg_len, "pages": len(out), "last_game": None,
                   "samples": ex.n_samples, "noscreen": ex.n_noscreen})
    return out


SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE videos(id INTEGER PRIMARY KEY, path TEXT UNIQUE, name TEXT, duration REAL, fps REAL,
                    n_pages INTEGER, n_games INTEGER, game_min INTEGER, game_max INTEGER,
                    indexed_at TEXT, index_seconds REAL);
CREATE TABLE pages(id INTEGER PRIMARY KEY, video_id INTEGER, t_start REAL, t_end REAL, frame INTEGER,
                   base INTEGER, digit_cost REAL, n_frames INTEGER, inliers INTEGER, codes TEXT);
CREATE TABLE games(game INTEGER PRIMARY KEY, codes TEXT, conf TEXT, video_id INTEGER, page INTEGER,
                   position INTEGER, t_start REAL, t_end REAL, frame INTEGER, n_obs INTEGER, digit_cost REAL);
CREATE INDEX games_codes ON games(codes);
"""
def db_codes(db_path: str | Path) -> list:
    """Kody figur zapisane w bazie (zestaw maszyny); dla starszych baz — Hot Fun."""
    import json as _json
    try:
        con = sqlite3.connect(str(db_path))
        row = con.execute("SELECT value FROM meta WHERE key='codes'").fetchone()
        con.close()
        return _json.loads(row[0]) if row else list(CODES)
    except sqlite3.Error:
        return list(CODES)


def _decode_row(codes: str, conf: str, alphabet: list | None = None) -> tuple[np.ndarray, np.ndarray]:
    lut = {c: k for k, c in enumerate(alphabet or CODES)}
    cls = np.array([lut.get(ch, UNKNOWN) for ch in codes], np.int32)
    cf = np.array([float(x) for x in conf.split(",")], np.float32) if conf else np.zeros(15, np.float32)
    return cls, cf


def check_machine(db_path: str | Path, machine: str) -> None:
    """Baza należy do jednej maszyny: numery gier różnych maszyn to różne gry."""
    db = open_db(db_path)
    row = db.execute("SELECT value FROM meta WHERE key='machine'").fetchone()
    if row is None:
        db.execute("INSERT INTO meta VALUES('machine', ?)", (machine,))
        db.commit()
    elif row[0] != machine:
        db.close()
        raise ValueError(f"Baza {db_path} należy do maszyny '{row[0]}', a wybrano '{machine}'. "
                         f"Użyj --db gry_{machine}.db.")
    db.close()


def open_db(db_path: str | Path, new: bool = False) -> sqlite3.Connection:
    """Otwiera wspólną bazę gier (tworzy, jeśli nie istnieje)."""
    db_path = Path(db_path)
    if new and db_path.exists():
        db_path.unlink()
    exists = db_path.exists()
    db = sqlite3.connect(str(db_path))
    if not exists:
        db.executescript(SCHEMA)
    elif not db.execute("SELECT name FROM sqlite_master WHERE name='videos'").fetchone():
        db.close()
        raise RuntimeError(f"{db_path} ma stary format. Utwórz nową bazę (--nowa) albo podaj inny plik --db.")
    return db


def merge_observations(obs: list[tuple[np.ndarray, np.ndarray]], n_cls: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Kilka obserwacji tej samej gry -> głosowanie ważone pewnością dla każdej komórki."""
    n_cls = n_cls or max([len(CODES)] + [int(c.max()) + 1 for c, _ in obs if len(c)])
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
                segment_s: float | None = None, pages_dir: str | None = None,
                progress: Callable[[dict], None] | None = None) -> dict:
    """Jeden plik (zgodność wstecz) — patrz index_videos."""
    return index_videos([path], profile_dir, db_path, workers, segment_s,
                        [pages_dir] if pages_dir else None, progress)[0]


def index_videos(paths: list[str], profile_dir: str, db_path: str | Path, workers: int | None = None,
                 segment_s: float | None = None, pages_dirs: list[str] | None = None,
                 progress: Callable[[dict], None] | None = None, bounds: list | None = None) -> list[dict]:
    """Indeksuje wiele plików naraz: odcinki WSZYSTKICH plików trafiają do jednej puli procesów,
    więc procesor jest w pełni zajęty także na granicach plików. Plik, którego odcinki są gotowe,
    jest od razu dekodowany i zapisywany do bazy (w głównym procesie), a pula liczy dalej.
    `progress` dostaje zdarzenia postępu (patrz hotfun.cam.status.ConsoleStatus)."""
    prof = Profile.load(profile_dir)
    workers = workers or default_workers()
    # jeden wątek obliczeń na proces (procesów jest tyle, ile rdzeni); inaczej biblioteki
    # numeryczne (OpenBLAS/MKL) uruchamiają własne wątki i procesy wzajemnie się zagłuszają
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[var] = "1"
    infos = [probe(p) for p in paths]
    for p_, b_ in zip(paths, bounds or ["auto"] * len(paths)):
        _BOUNDS[str(p_)] = b_
    pages_dirs = pages_dirs or [None] * len(paths)
    for d in pages_dirs:
        if d:
            os.makedirs(d, exist_ok=True)
    total = sum(i.duration for i in infos)
    seg = segment_s or float(np.clip(total / (workers * 6), 30.0, 120.0))
    overlap = 2.0
    jobs = []      # (nr pliku, start, długość, do kiedy, id odcinka)
    for vi, info in enumerate(infos):
        for st in np.arange(0.0, info.duration, seg):
            jobs.append((vi, float(st), float(min(seg + overlap, info.duration - st)), float(st + seg), len(jobs)))
    t0 = time.time()
    report = progress or (lambda ev: None)
    report({"type": "start", "duration": total, "workers": workers, "segments": len(jobs),
            "name": ", ".join(Path(p).name for p in paths)})
    results: dict[int, list] = {i: [None] * sum(1 for j in jobs if j[0] == i) for i in range(len(paths))}
    left = {i: len(results[i]) for i in results}
    order_in_video = {}
    for j in jobs:
        order_in_video[j[4]] = sum(1 for q in jobs if q[0] == j[0] and q[4] < j[4])
    stats = [None] * len(paths)

    def finished(vi: int) -> None:
        stats[vi] = _finalize(paths[vi], infos[vi], prof, results[vi], db_path, t0, report)

    if workers == 1:
        class _Direct:              # w tym samym procesie: zdarzenia od razu do statusu
            put = staticmethod(report)
        for vi, st, du, ku, sid in jobs:
            results[vi][order_in_video[sid]] = _segment(paths[vi], str(profile_dir), st, du, ku, pages_dirs[vi], sid, _Direct)
            left[vi] -= 1
            if not left[vi]:
                finished(vi)
    else:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Manager() as mgr:
            q = mgr.Queue()
            with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
                futs = {ex.submit(_segment, paths[vi], str(profile_dir), st, du, ku, pages_dirs[vi], sid, q): (vi, sid)
                        for vi, st, du, ku, sid in jobs}
                pending = set(futs)
                while pending:
                    done, pending = wait(pending, timeout=0.3, return_when=FIRST_COMPLETED)
                    while True:
                        try:
                            report(q.get_nowait())
                        except Exception:
                            break
                    for f in done:
                        vi, sid = futs[f]
                        results[vi][order_in_video[sid]] = f.result()
                        left[vi] -= 1
                        if not left[vi]:
                            finished(vi)       # pula liczy w tym czasie odcinki pozostałych plików
    report({"type": "done"})
    return stats


_BOUNDS: dict = {}     # ścieżka -> (lo, hi) | None | "auto" (z nazwy pliku)


def _finalize(path: str, info, prof: Profile, results: list, db_path, t0: float, report) -> dict:
    """Dekodowanie numerów całego pliku i zapis jego gier do bazy."""
    report({"type": "phase", "text": f"{Path(path).name}: odczyt numerów gier dla całej sekwencji stron..."})
    pages = [p for r in results for p in r]
    pages.sort(key=lambda p: p.t_start)

    # numery gier: dekodowanie całej sekwencji stron naraz
    dig = DigitModel.load(prof.model_path("digits.npz"))
    alphabet = SymbolModel.load(prof.model_path("symbols.npz")).codes
    bounds = _BOUNDS.get(str(path), "auto")
    if bounds == "auto":
        bounds = range_from_name(str(path))
    if bounds:
        report({"type": "phase", "text": f"{Path(path).name}: zakres numerów {bounds[0]}–{bounds[1]}"})
    seq = decode_sequence([p.digit_costs for p in pages], max(prof.number_lengths), bounds=bounds or None)
    kept = drop_islands([b for b, _ in seq])
    from .repair import repair, repair_pages
    kept, notes = repair(kept, [p.classes for p in pages])
    kept, notes2 = repair_pages(kept, [p.classes for p in pages])
    notes += notes2
    for n in notes:
        report({"type": "phase", "text": f"{Path(path).name}: naprawa numeracji — {n}"})
    seq = [(k, c) if k is not None else (None, c) for k, (_, c) in zip(kept, seq)]

    # budowa bębnów: strona, na której wiele kolumn jest niemożliwych, to zły kadr/odczyt -> jej figur nie używamy
    reel = None
    if prof.raw.get("reel_triplets"):
        from .reels import ReelChecker
        reel = ReelChecker(prof.raw["reel_triplets"], alphabet)
    n_bad_pages = 0
    games: dict[int, dict] = {}
    for pid, (p, (base, cost)) in enumerate(zip(pages, seq), 1):
        if base is None:
            continue
        if reel is not None and reel.page_bad_fraction(p.classes) >= BAD_PAGE_FRACTION:
            n_bad_pages += 1
            continue
        for i in range(9):
            g = games.setdefault(base + i, {"obs": [], "first": None, "cost": 9.0})
            g["obs"].append((p.classes[i], p.conf[i]))
            if g["first"] is None or cost < g["cost"]:
                g["first"] = (pid, i + 1, p.t_start, p.t_end)
                g["cost"] = cost

    report({"type": "phase", "text": f"{Path(path).name}: zapis {len(games)} gier do bazy {db_path}..."})
    db = open_db(db_path)
    vpath = str(Path(path).resolve())
    old = db.execute("SELECT id FROM videos WHERE path=?", (vpath,)).fetchone()
    if old:   # ponowne indeksowanie tego samego pliku: usuń jego strony (gry zostaną nadpisane/scalone)
        db.execute("DELETE FROM pages WHERE video_id=?", (old[0],))
        db.execute("DELETE FROM games WHERE video_id=?", (old[0],))
        db.execute("DELETE FROM videos WHERE id=?", (old[0],))
    gmin = min(games) if games else None
    gmax = max(games) if games else None
    cur = db.execute("INSERT INTO videos(path, name, duration, fps, n_pages, n_games, game_min, game_max, "
                     "indexed_at, index_seconds) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (vpath, Path(path).name, info.duration, info.fps, len(pages), len(games), gmin, gmax,
                      datetime.now().isoformat(timespec="seconds"), round(time.time() - t0, 1)))
    vid = cur.lastrowid
    pid0 = (db.execute("SELECT MAX(id) FROM pages").fetchone()[0] or 0)
    db.executemany("INSERT INTO pages VALUES(?,?,?,?,?,?,?,?,?,?)", [
        (pid0 + pid, vid, p.t_start, p.t_end, int(round(p.t_start * info.fps)), b, float(c), p.n_frames, p.inliers,
         "|".join(codes_to_text(p.classes[i], alphabet) for i in range(9)))
        for pid, (p, (b, c)) in enumerate(zip(pages, seq), 1)])
    merged = 0
    existing = {}
    if games:
        existing = {r[0]: r[1:] for r in db.execute(
            "SELECT game, codes, conf, n_obs, digit_cost, video_id, page, position, t_start, t_end, frame "
            "FROM games WHERE game BETWEEN ? AND ?", (min(games), max(games)))}
    rows = []
    n_fixed = 0
    for gnum, g in sorted(games.items()):
        obs = list(g["obs"])
        pid, pos, ts, te = g["first"]
        loc = (vid, pid0 + pid, pos, ts, te, int(round(ts * info.fps)), float(g["cost"]))
        n_obs = len(obs)
        prev = existing.get(gnum)
        if prev:   # ta sama gra w innym pliku: scal figury, zostaw lepiej odczytaną lokalizację
            merged += 1
            obs.append(_decode_row(prev[0], prev[1], alphabet))
            n_obs += prev[2]
            if prev[3] <= g["cost"]:
                loc = (prev[4], prev[5], prev[6], prev[7], prev[8], prev[9], prev[3])
        cls, conf = merge_observations(obs, len(alphabet))
        if reel is not None:
            cls, conf, nfix = reel.correct(cls, conf)
            n_fixed += nfix
        rows.append((gnum, codes_to_text(cls, alphabet), ",".join(f"{c:.2f}" for c in conf), loc[0], loc[1], loc[2],
                     loc[3], loc[4], loc[5], n_obs, loc[6]))
    db.executemany("INSERT OR REPLACE INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
    if reel is not None:
        report({"type": "phase", "text": f"{Path(path).name}: budowa bębnów — pominięte złe strony {n_bad_pages}, "
                                         f"poprawione/uzupełnione pola figur {n_fixed}"})
    import json as _json
    db.execute("INSERT OR REPLACE INTO meta VALUES('codes', ?)", (_json.dumps(alphabet),))
    db.commit()
    total = db.execute("SELECT COUNT(*), COUNT(DISTINCT video_id) FROM games").fetchone()
    db.close()
    return {"mode": "camera", "video": vpath, "duration": info.duration, "fps": info.fps,
            "n_pages": len(pages), "n_games": len(games), "game_min": gmin, "game_max": gmax,
            "merged_with_existing": merged, "db_games_total": total[0], "db_videos": total[1],
            "index_seconds": round(time.time() - t0, 1)}


# ----------------------------------------------------------------------------- wyszukiwanie
@dataclass
class GameHit:
    game: int
    codes: str
    video: str
    matches: int
    mismatches: int
    unknown: int
    page: int
    position: int
    t_start: float
    frame: int
    n_obs: int


def search(db_path: str | Path, query: np.ndarray, limit: int = 20, max_mismatches: int = 3,
           min_known: int = 10) -> list[GameHit]:
    """Ranking gier: najpierw najmniej niezgodnych figur, potem najwięcej zgodnych.
    Figura nieczytelna w nagraniu (?) ani w zapytaniu (?) nie liczy się jako niezgodna."""
    db = sqlite3.connect(str(db_path))
    rows = db.execute("SELECT g.game, g.codes, g.page, g.position, g.t_start, g.frame, g.n_obs, v.name "
                      "FROM games g LEFT JOIN videos v ON v.id = g.video_id").fetchall()
    db.close()
    if not rows:
        return []
    lut = {c: k for k, c in enumerate(db_codes(db_path))}
    arr = np.array([[lut.get(ch, UNKNOWN) for ch in r[1]] for r in rows], np.int32)
    q = np.asarray(query, np.int32)[None, :]
    known = (arr >= 0) & (q >= 0)
    match = ((arr == q) & known).sum(1)
    mism = ((arr != q) & known).sum(1)
    unk = 15 - known.sum(1)
    # gry prawie całkiem nieczytelne (zasłonięte) nie są wiarygodnymi kandydatami
    q_known = int((q >= 0).sum())
    need = min(min_known, q_known)
    mism = np.where(known.sum(1) >= need, mism, 99)
    # nieczytelne pole to połowa niezgodności: układ 14/15 z 1 różnicą wygrywa z 13/15 z 2 polami '?'
    score = mism + 0.5 * unk
    order = np.lexsort((mism, -match, score))
    hits = []
    for k in order:
        if mism[k] > max_mismatches or (limit and len(hits) >= limit):
            break
        r = rows[k]
        hits.append(GameHit(r[0], r[1], r[7] or "", int(match[k]), int(mism[k]), int(unk[k]), r[2], r[3], r[4],
                            r[5], r[6]))
    return hits


def game_info(db_path: str | Path, game: int) -> tuple | None:
    """(gra, kody, strona, pozycja, t_start, t_end, klatka, n_obs, koszt cyfr, ścieżka wideo, nazwa wideo)."""
    db = sqlite3.connect(str(db_path))
    r = db.execute("SELECT g.game, g.codes, g.page, g.position, g.t_start, g.t_end, g.frame, g.n_obs, g.digit_cost, "
                   "v.path, v.name FROM games g LEFT JOIN videos v ON v.id = g.video_id WHERE g.game=?",
                   (game,)).fetchone()
    db.close()
    return r


def list_videos(db_path: str | Path) -> list[tuple]:
    db = sqlite3.connect(str(db_path))
    r = db.execute("SELECT name, game_min, game_max, n_games, duration, indexed_at FROM videos ORDER BY game_min").fetchall()
    db.close()
    return r


def merge_databases(target: str | Path, source: str | Path) -> dict:
    """Dołącza bazę `source` (np. z innego komputera) do `target`. Obie muszą dotyczyć tej samej
    maszyny. Gry obecne w obu bazach są scalane głosowaniem figur (jak przy wielu plikach)."""
    src = sqlite3.connect(str(source))
    if not src.execute("SELECT name FROM sqlite_master WHERE name='videos'").fetchone():
        src.close()
        raise RuntimeError(f"{source} nie jest bazą gier tego programu.")
    sm = src.execute("SELECT value FROM meta WHERE key='machine'").fetchone()
    if sm:
        check_machine(target, sm[0])
    db = open_db(target)
    tm = db.execute("SELECT value FROM meta WHERE key='machine'").fetchone()
    if tm is None and sm:
        db.execute("INSERT INTO meta VALUES('machine', ?)", (sm[0],))
    # pliki wideo: ten sam plik (ścieżka) = ta sama pozycja; inne dopisujemy z nowym id
    vmap = {}
    for row in src.execute("SELECT * FROM videos").fetchall():
        old_id, path = row[0], row[1]
        hit = db.execute("SELECT id FROM videos WHERE path=?", (path,)).fetchone()
        if hit:
            vmap[old_id] = hit[0]
        else:
            vmap[old_id] = db.execute("INSERT INTO videos(path, name, duration, fps, n_pages, n_games, game_min, game_max, "
                                      "indexed_at, index_seconds) VALUES(?,?,?,?,?,?,?,?,?,?)", row[1:]).lastrowid
    pid0 = db.execute("SELECT COALESCE(MAX(id), 0) FROM pages").fetchone()[0]
    pages = src.execute("SELECT * FROM pages").fetchall()
    db.executemany("INSERT INTO pages VALUES(?,?,?,?,?,?,?,?,?,?)",
                   [(pid0 + r[0], vmap.get(r[1], r[1])) + tuple(r[2:]) for r in pages])
    existing = {r[0]: r[1:] for r in db.execute("SELECT game, codes, conf, n_obs, digit_cost FROM games")}
    alphabet = db_codes(source)
    if db_codes(target) != alphabet and existing:
        raise ValueError("Bazy mają różne zestawy figur (inne gry) — nie można ich połączyć.")
    sc = src.execute("SELECT value FROM meta WHERE key='codes'").fetchone()
    if sc:
        db.execute("INSERT OR REPLACE INTO meta VALUES('codes', ?)", (sc[0],))
    added = merged = 0
    rows = []
    for r in src.execute("SELECT game, codes, conf, video_id, page, position, t_start, t_end, frame, n_obs, digit_cost "
                         "FROM games"):
        game, codes, conf, vid, page, pos, ts, te, frame, n_obs, cost = r
        loc = (vmap.get(vid, vid), pid0 + page, pos, ts, te, frame, cost)
        prev = existing.get(game)
        if prev:
            merged += 1
            cls, cf = merge_observations([_decode_row(codes, conf, alphabet), _decode_row(prev[0], prev[1], alphabet)],
                                         len(alphabet))
            codes, conf = codes_to_text(cls, alphabet), ",".join(f"{c:.2f}" for c in cf)
            n_obs += prev[2]
            if prev[3] <= cost:   # zostaw lokalizację lepiej odczytaną
                loc = db.execute("SELECT video_id, page, position, t_start, t_end, frame, digit_cost FROM games "
                                 "WHERE game=?", (game,)).fetchone()
        else:
            added += 1
        rows.append((game, codes, conf, loc[0], loc[1], loc[2], loc[3], loc[4], loc[5], n_obs, loc[6]))
    db.executemany("INSERT OR REPLACE INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    total = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    db.close()
    src.close()
    return {"added": added, "merged": merged, "total": total}


@dataclass
class SequenceHit:
    first_game: int          # numer gry dla PIERWSZEGO układu ciągu
    direction: int           # +1: kolejne układy mają numery rosnące, -1: malejące
    matches: int
    mismatches: int
    unknown: int
    missing: int             # ile gier ciągu nie ma w bazie
    per_layout: list         # [(numer gry, kody w bazie, zgodne, niezgodne, nieczytelne)]
    video: str
    t_start: float


def search_sequence(db_path: str | Path, queries: list[np.ndarray], max_mismatches: int | None = None,
                    directions=(1,), limit: int = 0, min_known: int = 10) -> list[SequenceHit]:
    """Szuka CIĄGU kolejnych układów: układ k ma numer gry = pierwszy + k*kierunek.
    Nawet gdy pojedynczy układ jest słabo czytelny, ciąg kilku układów jest jednoznaczny."""
    db = sqlite3.connect(str(db_path))
    rows = db.execute("SELECT g.game, g.codes, g.t_start, v.name FROM games g LEFT JOIN videos v ON v.id = g.video_id").fetchall()
    db.close()
    if not rows:
        return []
    lut = {c: k for k, c in enumerate(db_codes(db_path))}
    games = np.array([r[0] for r in rows], np.int64)
    arr = np.array([[lut.get(ch, UNKNOWN) for ch in r[1]] for r in rows], np.int32)
    lo, hi = int(games.min()), int(games.max())
    table = np.full((hi - lo + 1, 15), -2, np.int32)          # -2 = brak gry w bazie
    table[games - lo] = arr
    row_of = np.full(hi - lo + 1, -1, np.int64)
    row_of[games - lo] = np.arange(len(rows))
    n = len(queries)
    if max_mismatches is None:
        max_mismatches = 2 * n
    out = []
    for d in directions:
        starts = np.arange(lo, hi + 1, dtype=np.int64)
        tot_m = np.zeros(len(starts), np.int64); tot_x = np.zeros(len(starts), np.int64)
        tot_u = np.zeros(len(starts), np.int64); miss = np.zeros(len(starts), np.int64)
        for k, q in enumerate(queries):
            idx = starts + d * k - lo
            ok = (idx >= 0) & (idx < len(table))
            t = np.full((len(starts), 15), -2, np.int32)
            t[ok] = table[idx[ok]]
            absent = t[:, 0] == -2
            known = (t >= 0) & (q[None, :] >= 0)
            m = ((t == q[None, :]) & known).sum(1); x = ((t != q[None, :]) & known).sum(1)
            u = np.where(absent, 0, 15 - known.sum(1) - (q < 0).sum())
            tot_m += np.where(absent, 0, m); tot_x += np.where(absent, 0, x); tot_u += u; miss += absent
        # co najmniej połowa układów ciągu musi być w bazie
        good = (miss <= n // 2) & (tot_x <= max_mismatches) & (tot_m >= min(min_known, 15) * (n - miss) * 0.6)
        for i in np.where(good)[0]:
            g0 = int(starts[i]); per = []
            for k in range(n):
                g = g0 + d * k
                r = row_of[g - lo] if lo <= g <= hi else -1
                if r < 0:
                    per.append((g, None, 0, 0, 0)); continue
                c = arr[r]; q = queries[k]; kn = (c >= 0) & (q >= 0)
                per.append((g, rows[r][1], int(((c == q) & kn).sum()), int(((c != q) & kn).sum()), int(15 - kn.sum() - (q < 0).sum())))
            first = next((p for p in per if p[1] is not None), None)
            r0 = row_of[first[0] - lo]
            out.append(SequenceHit(g0, d, int(tot_m[i]), int(tot_x[i]), int(tot_u[i]), int(miss[i]), per,
                                   rows[r0][3] or "", float(rows[r0][2])))
    out.sort(key=lambda h: (h.mismatches + 0.5 * h.unknown + 7.5 * h.missing, -h.matches))
    return out[:limit] if limit else out
