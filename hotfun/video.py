"""Strumieniowe czytanie wideo przez ffmpeg (pamięć stała, niezależna od rozmiaru pliku)."""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import Iterator

import numpy as np

from .config import Box


def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # pragma: no cover
        raise RuntimeError("Nie znaleziono ffmpeg. Zainstaluj ffmpeg (PATH) albo: pip install imageio-ffmpeg") from e


@dataclass
class VideoInfo:
    width: int
    height: int
    fps: float
    duration: float
    source_fps: float = 0.0  # kl/s ORYGINAŁU (gdy plik był zmniejszony poleceniem 'shrink'); do numerów klatek

    def __post_init__(self) -> None:
        if not self.source_fps:
            self.source_fps = self.fps


def probe(path: str) -> VideoInfo:
    """Metadane z nagłówka `ffmpeg -i` (nie wymaga ffprobe)."""
    p = subprocess.run([ffmpeg_exe(), "-hide_banner", "-nostdin", "-i", str(path)],
                       capture_output=True, text=True, errors="replace")
    txt = p.stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    if not m:
        raise RuntimeError(f"Nie można odczytać pliku wideo: {path}\n{txt[-800:]}")
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    vline = next((ln for ln in txt.splitlines() if "Video:" in ln), "")
    size = re.search(r"[ ,](\d{2,5})x(\d{2,5})[ ,\[]", vline)
    fps = re.search(r"([\d.]+)\s*fps", vline) or re.search(r"([\d.]+)\s*tbr", vline)
    if not size or not fps:
        raise RuntimeError(f"Brak strumienia wideo w pliku: {path}")
    src = re.search(r"hotfun_source_fps=([\d.]+)", txt)
    return VideoInfo(int(size[1]), int(size[2]), float(fps[1]), duration, float(src[1]) if src else 0.0)


def iter_samples(path: str, crop: Box, sample_fps: float, start: float = 0.0,
                 duration: float | None = None,
                 scale: tuple[int, int] | None = None, threads: int = 0) -> Iterator[tuple[float, np.ndarray]]:
    """Generuje (czas_w_sekundach, wycinek BGR) co 1/sample_fps sekundy.

    `scale` = (szer, wys): klatka jest najpierw skalowana do tego rozmiaru, potem przycinana."""
    x, y, w, h = crop
    cmd = [ffmpeg_exe(), "-v", "error", "-nostdin"]
    if threads:
        cmd += ["-threads", str(threads)]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    if duration is not None:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-i", str(path), "-an", "-sn", "-dn",
            "-vf", f"fps={sample_fps}," + (f"scale={scale[0]}:{scale[1]}:flags=area," if scale else "")
            + f"crop={w}:{h}:{x}:{y}",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    nbytes = w * h * 3
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=nbytes * 2)
    i = 0
    try:
        while True:
            buf = proc.stdout.read(nbytes)
            if len(buf) < nbytes:
                break
            yield start + i / sample_fps, np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            i += 1
    finally:
        proc.stdout.close()
        err = proc.stderr.read().decode(errors="replace")
        proc.stderr.close()
        rc = proc.wait()
        if rc not in (0, None) and i == 0:
            raise RuntimeError(f"ffmpeg zakończył się błędem ({rc}): {err[-800:]}")


def read_frame(path: str, at: float) -> np.ndarray:
    """Jedna pełna klatka w chwili `at` (do kalibracji)."""
    info = probe(path)
    frames = list(iter_samples(path, (0, 0, info.width, info.height), sample_fps=info.fps, start=at, duration=1.0 / info.fps * 1.5))
    if not frames:
        raise RuntimeError(f"Brak klatki w chwili {at}s")
    return frames[0][1].copy()
