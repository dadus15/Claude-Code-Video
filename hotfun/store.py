"""Indeks w SQLite: figury, sceny i układy (kody 15 figur)."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .codebook import Codebook

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE symbols(id INTEGER PRIMARY KEY, count INTEGER, proto BLOB, sample BLOB);
CREATE TABLE scenes(id INTEGER PRIMARY KEY, t_start REAL, t_end REAL, frame_start INTEGER, frame_end INTEGER);
CREATE TABLE layouts(scene_id INTEGER, layout INTEGER, code TEXT, PRIMARY KEY(scene_id, layout));
CREATE INDEX layouts_code ON layouts(code);
"""


def encode_code(codes) -> str:
    return ",".join(str(int(c)) for c in codes)


@dataclass
class Hit:
    scene: int         # numer sceny (od 1)
    layout: int        # numer układu 1..9 (wierszami od lewego górnego)
    t_start: float
    t_end: float
    frame_start: int
    frame_end: int
    matches: int       # ile z 15 figur się zgadza


@dataclass
class SceneRow:
    id: int
    t_start: float
    t_end: float
    frame_start: int
    frame_end: int


class Store:
    def __init__(self, path: str | Path, create: bool = False):
        path = Path(path)
        if create:
            if path.exists():
                path.unlink()
        elif not path.exists():
            raise FileNotFoundError(f"Brak indeksu: {path}. Najpierw uruchom 'index'.")
        self.db = sqlite3.connect(str(path))
        if create:
            self.db.executescript(SCHEMA)
        self._codes_cache: np.ndarray | None = None

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    # --- meta ---
    def set_meta(self, d: dict) -> None:
        self.db.executemany("INSERT OR REPLACE INTO meta VALUES(?, ?)", [(k, json.dumps(v)) for k, v in d.items()])
        self.db.commit()

    def meta(self) -> dict:
        return {k: json.loads(v) for k, v in self.db.execute("SELECT key, value FROM meta")}

    # --- figury ---
    def save_symbols(self, cb: Codebook) -> None:
        rows = []
        for i in range(len(cb)):
            s = cb.samples[i]
            png = cv2.imencode(".png", s)[1].tobytes() if s is not None else None
            rows.append((i, int(cb.counts[i]), cb.protos[i].astype(np.float32).tobytes(), png))
        self.db.execute("DELETE FROM symbols")
        self.db.executemany("INSERT INTO symbols VALUES(?, ?, ?, ?)", rows)
        self.set_meta({"symbol_threshold": cb.threshold})

    def load_codebook(self) -> Codebook:
        rows = self.db.execute("SELECT id, count, proto, sample FROM symbols ORDER BY id").fetchall()
        thr = self.meta().get("symbol_threshold", 0.08)
        if not rows:
            return Codebook(thr)
        protos = np.stack([np.frombuffer(r[2], np.float32) for r in rows])
        samples = [cv2.imdecode(np.frombuffer(r[3], np.uint8), cv2.IMREAD_COLOR) if r[3] else None for r in rows]
        return Codebook(thr, protos, np.array([r[1] for r in rows]), samples)

    # --- sceny ---
    def save_scenes(self, scenes: list[tuple[float, float, int, int]], codes: np.ndarray, fps: float) -> None:
        self.db.execute("DELETE FROM scenes")
        self.db.execute("DELETE FROM layouts")
        self.db.executemany("INSERT INTO scenes VALUES(?, ?, ?, ?, ?)",
                            [(i + 1, float(a), float(b), int(fa), int(fb)) for i, (a, b, fa, fb) in enumerate(scenes)])
        self.db.executemany("INSERT INTO layouts VALUES(?, ?, ?)",
                            [(i + 1, j + 1, encode_code(codes[i, j]))
                             for i in range(len(scenes)) for j in range(codes.shape[1])])
        self.set_meta({"fps": fps, "n_scenes": len(scenes)})
        self._codes_cache = None

    def scenes(self) -> list[SceneRow]:
        return [SceneRow(*r) for r in self.db.execute("SELECT * FROM scenes ORDER BY id")]

    def scene_codes(self) -> np.ndarray:
        """(N, 9, 15) kody figur wszystkich scen."""
        if self._codes_cache is None:
            rows = self.db.execute("SELECT scene_id, layout, code FROM layouts ORDER BY scene_id, layout").fetchall()
            if not rows:
                self._codes_cache = np.zeros((0, 9, 15), np.int32)
            else:
                n = rows[-1][0]
                arr = np.array([[int(v) for v in r[2].split(",")] for r in rows], np.int32)
                self._codes_cache = arr.reshape(n, -1, arr.shape[1])
        return self._codes_cache

    # --- wyszukiwanie ---
    def find(self, codes, min_matches: int | None = None) -> list[Hit]:
        """Układy identyczne z `codes` (lub z co najmniej `min_matches` zgodnymi figurami)."""
        codes = np.asarray(codes, np.int32).reshape(-1)
        full = len(codes)
        sc = {r.id: r for r in self.scenes()}
        hits: list[Hit] = []
        if min_matches is None or min_matches >= full:
            for sid, lay in self.db.execute("SELECT scene_id, layout FROM layouts WHERE code = ? ORDER BY scene_id, layout",
                                            (encode_code(codes),)):
                r = sc[sid]
                hits.append(Hit(sid, lay, r.t_start, r.t_end, r.frame_start, r.frame_end, full))
            return hits
        all_codes = self.scene_codes()
        m = (all_codes == codes[None, None, :]).sum(axis=2)
        for si, li in zip(*np.nonzero(m >= min_matches)):
            r = sc[int(si) + 1]
            hits.append(Hit(int(si) + 1, int(li) + 1, r.t_start, r.t_end, r.frame_start, r.frame_end, int(m[si, li])))
        hits.sort(key=lambda h: (-h.matches, h.scene, h.layout))
        return hits
