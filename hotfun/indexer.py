"""Indeksowanie całego wideo: równoległe odcinki -> sceny -> kody figur -> SQLite."""
from __future__ import annotations

import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Callable

import numpy as np

from .codebook import Codebook
from .config import Config
from .features import SceneExtractor
from .stability import SceneDetector
from .store import Store
from .video import iter_samples, probe


def _index_segment(path: str, cfg: Config, start: float, duration: float) -> dict:
    """Przetwarza jeden odcinek czasu w osobnym procesie; słownik figur jest lokalny."""
    bx, by, bw, bh = cfg.bbox()
    ext = SceneExtractor(cfg, origin=(bx, by))
    det = SceneDetector(cfg.stable_threshold, cfg.min_stable)
    cb = Codebook(cfg.symbol_threshold)
    scenes, codes = [], []
    n_samples = 0

    def handle(found):
        for sc in found:
            frame = sc.payload
            def sample(i, frame=frame):
                return ext.cell_image(frame, i // cfg.cells_per_layout, i % cfg.cells_per_layout)
            ids = cb.assign(sc.feats.reshape(-1, sc.feats.shape[-1]), sample_fn=sample)
            scenes.append((sc.t_start, sc.t_end))
            codes.append(ids.reshape(len(cfg.layouts), cfg.cells_per_layout))

    for t, frame in iter_samples(path, (bx, by, bw, bh), cfg.sample_fps, start=start, duration=duration):
        n_samples += 1
        handle(det.push(t, ext.features(frame), frame))
    handle(det.flush())
    return {"start": start, "codebook": cb.to_arrays(), "scenes": scenes,
            "codes": np.array(codes, np.int32).reshape(-1, len(cfg.layouts), cfg.cells_per_layout),
            "n_samples": n_samples}


def _fmt_eta(s: float) -> str:
    s = int(max(0, s))
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def default_progress(done: int, total: int, elapsed: float) -> None:
    eta = elapsed / done * (total - done) if done else 0
    print(f"\r  odcinki {done}/{total} ({100 * done / total:5.1f}%)  czas {_fmt_eta(elapsed)}  pozostało ~{_fmt_eta(eta)}",
          end="", file=sys.stderr, flush=True)
    if done == total:
        print(file=sys.stderr)


def index_video(path: str, cfg: Config, db_path: str | Path, workers: int | None = None,
                segment_s: float = 300.0, progress: Callable[[int, int, float], None] | None = None) -> dict:
    """Buduje indeks scen dla całego pliku. Zwraca statystyki."""
    info = probe(path)
    bx, by, bw, bh = cfg.bbox()
    if bx < 0 or by < 0 or bx + bw > info.width or by + bh > info.height:
        raise ValueError(f"Siatka {cfg.bbox()} wychodzi poza klatkę {info.width}x{info.height}. Popraw kalibrację.")
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    # zakładka między odcinkami, by scena na granicy nie zginęła (duplikaty są potem scalane)
    overlap = (cfg.min_stable + 2) / cfg.sample_fps
    starts = list(np.arange(0.0, info.duration, segment_s))
    jobs = [(float(s), float(min(segment_s + overlap, info.duration - s))) for s in starts]
    t0 = time.time()
    results: list[dict | None] = [None] * len(jobs)
    if workers == 1:
        for i, (s, d) in enumerate(jobs):
            results[i] = _index_segment(path, cfg, s, d)
            if progress:
                progress(i + 1, len(jobs), time.time() - t0)
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
            futs = {ex.submit(_index_segment, path, cfg, s, d): i for i, (s, d) in enumerate(jobs)}
            for n, f in enumerate(as_completed(futs), 1):
                results[futs[f]] = f.result()
                if progress:
                    progress(n, len(jobs), time.time() - t0)

    # 1) wspólny słownik figur
    g = Codebook(cfg.symbol_threshold)
    merged: list[tuple[float, float, np.ndarray]] = []
    for res in results:
        mapping = g.merge(Codebook.from_arrays(res["codebook"]))
        for (a, b), c in zip(res["scenes"], res["codes"]):
            merged.append((a, b, mapping[c] if len(mapping) else c))
    remap = g.consolidate()
    merged = [(a, b, remap[c]) for a, b, c in merged]

    # 2) scal kolejne identyczne sceny (zakładki odcinków, kursor nad siatką, pauzy)
    merged.sort(key=lambda s: s[0])
    final: list[list] = []
    for a, b, c in merged:
        if final and np.array_equal(final[-1][2], c):
            final[-1][0] = min(final[-1][0], a)
            final[-1][1] = max(final[-1][1], b)
        else:
            final.append([a, b, c])

    st = Store(db_path, create=True)
    st.save_symbols(g)
    rows = [(a, b, int(round(a * info.source_fps)), int(round(b * info.source_fps))) for a, b, _ in final]
    codes = np.stack([c for _, _, c in final]) if final else np.zeros((0, 9, cfg.cells_per_layout), np.int32)
    st.save_scenes(rows, codes, info.source_fps)
    stats = {"video": str(Path(path).resolve()), "video_size": os.path.getsize(path), "duration": info.duration,
             "width": info.width, "height": info.height, "config": cfg.to_dict(),
             "n_symbols": len(g), "n_samples": int(sum(r["n_samples"] for r in results)),
             "indexed_at": datetime.now().isoformat(timespec="seconds"), "index_seconds": round(time.time() - t0, 1)}
    st.set_meta(stats)
    st.close()
    stats["n_scenes"] = len(final)
    return stats
