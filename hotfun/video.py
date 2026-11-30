"""Strumieniowe czytanie wideo przez ffmpeg (pamięć stała, niezależna od rozmiaru pliku)."""
from __future__ import annotations

import os
import queue
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass
from typing import Iterator

import numpy as np

from .config import Box


HIGH_PRIORITY = False   # True: ffmpeg z priorytetem "powyżej normalnego" (Windows)


def _popen_kwargs() -> dict:
    if HIGH_PRIORITY and os.name == "nt":
        return {"creationflags": getattr(subprocess, "ABOVE_NORMAL_PRIORITY_CLASS", 0x00008000)}
    return {}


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
    rotation: int = 0        # obrót zapisany w pliku (telefony); szer./wys. są już PO obrocie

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
    width, height = int(size[1]), int(size[2])
    # telefony zapisują obraz poziomo z informacją "obróć o 90°"; ffmpeg obraca klatki przy dekodowaniu,
    # więc rozmiar klatek to rozmiar PO obrocie
    rot = re.search(r"rotation of (-?[\d.]+) degrees", txt, re.I) or re.search(r"\brotate\s*:\s*(-?\d+)", txt)
    rotation = int(round(float(rot[1]))) % 360 if rot else 0
    if rotation in (90, 270):
        width, height = height, width
    return VideoInfo(width, height, float(fps[1]), duration, float(src[1]) if src else 0.0, rotation)


def iter_samples(path: str, crop: Box, sample_fps: float, start: float = 0.0,
                 duration: float | None = None,
                 scale: tuple[int, int] | None = None, threads: int = 0,
                 prefetch: int = 8) -> Iterator[tuple[float, np.ndarray]]:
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
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=nbytes * 2, **_popen_kwargs())
    # Wątek odbierający klatki z wyprzedzeniem: ffmpeg dekoduje kolejne klatki, gdy Python liczy bieżącą
    # (bez tego dekoder i obliczenia pracują na zmianę, a rdzenie procesora czekają).
    frames: queue.Queue = queue.Queue(maxsize=prefetch)
    stop = threading.Event()

    def reader():
        try:
            while not stop.is_set():
                buf = proc.stdout.read(nbytes)
                if len(buf) < nbytes:
                    break
                while not stop.is_set():
                    try:
                        frames.put(buf, timeout=0.2)
                        break
                    except queue.Full:
                        continue
        finally:
            # znacznik końca; gdy odbiorca już skończył (kolejka pełna), nie czekamy na niego
            while True:
                try:
                    frames.put(None, timeout=0.2)
                    break
                except queue.Full:
                    if stop.is_set():
                        break

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    i = 0
    try:
        while True:
            buf = frames.get()
            if buf is None:
                break
            yield start + i / sample_fps, np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            i += 1
    finally:
        stop.set()
        if proc.poll() is None:
            proc.kill()
        th.join(timeout=5)
        proc.stdout.close()
        err = proc.stderr.read().decode(errors="replace")
        proc.stderr.close()
        rc = proc.wait()
        if rc not in (0, None) and i == 0 and not stop.is_set():
            raise RuntimeError(f"ffmpeg zakończył się błędem ({rc}): {err[-800:]}")


def read_frame(path: str, at: float) -> np.ndarray:
    """Jedna pełna klatka w chwili `at` (do kalibracji)."""
    info = probe(path)
    frames = list(iter_samples(path, (0, 0, info.width, info.height), sample_fps=info.fps, start=at, duration=1.0 / info.fps * 1.5))
    if not frames:
        raise RuntimeError(f"Brak klatki w chwili {at}s")
    return frames[0][1].copy()
