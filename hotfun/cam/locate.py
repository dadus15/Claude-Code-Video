"""Pewne odnalezienie konkretnej gry na nagraniu (podgląd, kontrola): dopasowanie zweryfikowane NUMERAMI.

Siatka 3x3 jest powtarzalna: gdy ekran jest częściowo poza kadrem, pojedyncze dopasowanie może się
przesunąć o jeden rząd/kolumnę układów. Dlatego sprawdzamy kilka klatek strony i przesunięcia siatki
o ±1 układ, a wybieramy wariant, w którym odczytane numery najlepiej pasują do oczekiwanego numeru strony.
"""
from __future__ import annotations

import cv2
import numpy as np

from ..video import iter_samples, probe
from .align import Aligner
from .digits import DigitModel, decode_sequence, emission, page_costs
from .profile import Profile


def _layout_pitch(prof: Profile) -> tuple[float, float]:
    c = prof.cells.reshape(9, 15, 2).mean(1)
    return float(np.median(np.abs(np.diff(c[[0, 1, 2], 0])))), float(np.median(np.abs(np.diff(c[[0, 3, 6], 1]))))


def locate_page(video: str, prof: Profile, base: int, t0: float, t1: float, max_frames: int = 8):
    """Zwraca (płótno kanoniczne, koszt numerów) dla strony o numerze `base` (pozycja 1) z przedziału czasu,
    albo (None, None), gdy się nie udało."""
    al = Aligner(prof)
    dig = DigitModel.load(prof.model_path("digits.npz"))
    px, py = _layout_pitch(prof)
    shifts = [np.array([[1, 0, dx * px], [0, 1, dy * py], [0, 0, 1]], np.float64) for dy in (0, -1, 1) for dx in (0, -1, 1)]
    info = probe(video)
    dur = max(t1 - t0, 1.0 / info.fps)
    fps = min(info.fps, max(2.0, (max_frames - 1) / dur))
    best = (None, 9e9, None)
    for _, f in iter_samples(video, (0, 0, info.width, info.height), fps, max(t0, 0.0), dur + 0.5 / info.fps):
        f = f.copy()
        H, inl = al.align(f)
        if H is None:
            continue
        for S in shifts:
            c = al.warp(f, S @ H)
            costs = page_costs(dig, prof.number_crops(c), prof.number_lengths, prof.raw.get("number_band"))
            if len(costs) < 3:
                continue
            read = decode_sequence([costs], max(prof.number_lengths))[0][0]
            e = emission(costs, base, max(prof.number_lengths))
            # najpierw dokładna zgodność odczytanego numeru strony, potem liczba widocznych numerów, potem koszt
            key = (read != base, -len(costs), e)
            if best[0] is None or key < best[2]:
                best = (c, e, key)
    return best[0], (best[1] if best[0] is not None else None), (best[2][0] is False if best[0] is not None else False)
