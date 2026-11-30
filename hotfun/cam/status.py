"""Bieżący status indeksowania w konsoli (działa w Windows cmd: tylko znak powrotu karetki)."""
from __future__ import annotations

import sys
import time


def fmt_hms(s: float) -> str:
    s = int(max(0, s))
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:d}:{s % 60:02d}"


class ConsoleStatus:
    """Zbiera postęp z procesów roboczych i rysuje jedną odświeżaną linię + wpis co 10%.

    Zdarzenia (słowniki):
      {"type": "start", "duration": s, "workers": n, "segments": k, "name": plik}
      {"type": "segment", "seg": i, "done_s": s, "pages": n, "last_game": nr | None, "finished": bool}
      {"type": "phase", "text": "..."}
      {"type": "done", "stats": {...}}
    """

    BAR = 20

    def __init__(self, stream=None, min_interval: float = 0.5, width: int = 118):
        self.out = stream or sys.stderr
        self.min_interval = min_interval
        self.width = width
        self.reset()

    def reset(self) -> None:
        self.t0 = time.time()
        self.duration = 0.0
        self.seg: dict[int, tuple[float, int]] = {}
        self.games: list[int] = []
        self.samples: dict[int, tuple[int, int]] = {}
        self.warned = False
        self.next_milestone = 10
        self._last_draw = 0.0
        self.workers = 1

    # --- stan ---
    @property
    def done_s(self) -> float:
        return sum(d for d, _ in self.seg.values())

    @property
    def pages(self) -> int:
        return sum(p for _, p in self.seg.values())

    @property
    def noscreen_frac(self) -> float:
        n = sum(a for a, _ in self.samples.values())
        return sum(b for _, b in self.samples.values()) / n if n else 0.0

    def line(self) -> str:
        el = time.time() - self.t0
        done = min(self.done_s, self.duration) if self.duration else self.done_s
        frac = done / self.duration if self.duration else 0.0
        fill = int(round(frac * self.BAR))
        bar = "#" * fill + "-" * (self.BAR - fill)
        speed = done / el if el > 0 else 0.0
        eta = (self.duration - done) / speed if speed > 0 else None
        parts = [f"  {fmt_hms(done)}/{fmt_hms(self.duration)} [{bar}] {100 * frac:5.1f}%",
                 f"stron {self.pages}", f"gier ~{self.pages * 9}"]
        rng = self.game_range()
        if rng:
            parts.append(f"nr {rng[0]}–{rng[1]}")
        if self.noscreen_frac > 0.2:
            parts.append(f"bez ekranu {100 * self.noscreen_frac:.0f}%")
        if done <= 0:
            parts.append("uruchamianie procesów...")
        elif el < 8 or frac < 0.02:
            parts.append(f"tempo {speed:.1f}x | szacowanie czasu...")
        else:
            parts.append(f"tempo {speed:.1f}x | zostało ~{fmt_hms(eta)}")
        return " | ".join(parts)

    def game_range(self) -> tuple[int, int] | None:
        """Zakres odczytanych numerów gier (1.–99. percentyl: odporny na pojedyncze pomyłki)."""
        if not self.games:
            return None
        g = sorted(self.games)
        lo = g[int(0.01 * (len(g) - 1))]
        hi = g[int(round(0.99 * (len(g) - 1)))]
        return lo, hi + 8

    def _draw(self, force: bool = False) -> None:
        now = time.time()
        if not force and now - self._last_draw < self.min_interval:
            return
        self._last_draw = now
        s = self.line()[: self.width]
        self.out.write("\r" + s.ljust(self.width))
        self.out.flush()

    def _print(self, text: str) -> None:
        self.out.write("\r" + " " * self.width + "\r" + text + "\n")
        self.out.flush()
        self._draw(force=True)

    # --- zdarzenia ---
    def __call__(self, ev: dict) -> None:
        t = ev.get("type")
        if t == "start":
            self.reset()
            self.duration = float(ev["duration"])
            self.workers = int(ev.get("workers", 1))
            self._print(f"  Start: {ev.get('segments', '?')} odcinków na {self.workers} procesach "
                        f"(pierwszy wynik pojawi się po kilku sekundach).")
        elif t == "segment":
            self.seg[ev["seg"]] = (float(ev["done_s"]), int(ev["pages"]))
            if "samples" in ev:
                self.samples[ev["seg"]] = (int(ev["samples"]), int(ev["noscreen"]))
            n = sum(a for a, _ in self.samples.values())
            if not self.warned and n >= 300 and self.noscreen_frac > 0.6:
                self.warned = True
                self._print(f"  UWAGA: w {100 * self.noscreen_frac:.0f}% klatek nie rozpoznaję ekranu automatu. "
                            "Inne ujęcie/automat? Przerwij (Ctrl+C) i zapisz klatkę: "
                            "py -m hotfun frame PLIK --at 00:10:00 --out klatka.png")
            g = ev.get("last_game")
            if g is not None:
                self.games.append(int(g))
            frac = 100 * self.done_s / self.duration if self.duration else 0
            while frac >= self.next_milestone and self.next_milestone <= 100:
                el = time.time() - self.t0
                r = self.game_range()
                rng = f", numery gier {r[0]}–{r[1]}" if r else ""
                self._print(f"  {self.next_milestone:3d}%  po {fmt_hms(el)}: przeanalizowano {fmt_hms(self.done_s)} "
                            f"nagrania, stron {self.pages}{rng}")
                self.next_milestone += 10
            self._draw()
        elif t == "phase":
            self._print(f"  {ev['text']}")
        elif t == "done":
            self._draw(force=True)
            self.out.write("\n")
            self.out.flush()
