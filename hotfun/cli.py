"""Interfejs wiersza poleceń: python -m hotfun <polecenie> ..."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from .calibrate import draw_preview, interactive, parse_box
from .config import Config, layouts_from_grid
from .imageio import imread, imwrite
from .indexer import default_progress, index_video
from .query import codes_from_frame, codes_from_layout_image
from .store import Store
from .video import probe, read_frame


def parse_time(s: str) -> float:
    """'01:02:03.5', '02:03', '3723.5' -> sekundy."""
    parts = [float(p) for p in s.replace(",", ".").split(":")]
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def fmt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


# ---------------------------------------------------------------- calibrate
def cmd_calibrate(a) -> int:
    if a.image:
        frame = imread(a.image)
    elif a.video:
        frame = read_frame(a.video, parse_time(a.at))
        if a.save_frame:
            imwrite(a.save_frame, frame)
    else:
        print("Podaj --image KLATKA.png albo --video PLIK --at CZAS", file=sys.stderr)
        return 2
    if a.layouts:
        layouts = [parse_box(s) for s in a.layouts.split(";") if s.strip()]
    elif a.grid:
        if not a.layout_size:
            print("Do --grid potrzebne jest też --layout-size SZER,WYS", file=sys.stderr)
            return 2
        gx, gy, gw, gh = parse_box(a.grid)
        lw, lh = (int(v) for v in a.layout_size.split(","))
        layouts = layouts_from_grid(gx, gy, gw, gh, lw, lh)
    else:
        layouts = interactive(frame)
    cfg = Config.load(a.out) if a.keep_thresholds and Path(a.out).exists() else None
    cfg = Config(layouts=layouts, **({k: v for k, v in cfg.to_dict().items() if k != "layouts"} if cfg else {}))
    h, w = frame.shape[:2]
    bx, by, bw, bh = cfg.bbox()
    if bx < 0 or by < 0 or bx + bw > w or by + bh > h:
        print(f"UWAGA: siatka {cfg.bbox()} wychodzi poza klatkę {w}x{h}", file=sys.stderr)
    cfg.save(a.out)
    prev = Path(a.out).with_suffix(".preview.png")
    imwrite(prev, draw_preview(frame, cfg))
    print(f"Zapisano konfigurację: {a.out}")
    print(f"Podgląd siatki:       {prev}  <- sprawdź, czy zielone ramki leżą na układach,")
    print("                       a czerwone ramki obejmują środek każdej figury.")
    return 0


# ---------------------------------------------------------------- index
def cmd_index(a) -> int:
    cfg = Config.load(a.config)
    if a.sample_fps:
        cfg.sample_fps = a.sample_fps
    db = a.db or str(Path(a.video).with_suffix(".hotfun.db"))
    info = probe(a.video)
    print(f"Wideo: {a.video}  {info.width}x{info.height}  {info.fps:g} kl/s  długość {fmt_time(info.duration)}")
    print(f"Analiza: {cfg.sample_fps:g} próbek/s, procesy: {a.workers or 'auto'}, indeks: {db}")
    stats = index_video(a.video, cfg, db, workers=a.workers, segment_s=a.segment, progress=default_progress)
    print(f"Gotowe w {fmt_time(stats['index_seconds'])}: scen {stats['n_scenes']}, "
          f"układów {stats['n_scenes'] * 9}, różnych figur {stats['n_symbols']}.")
    if stats["n_symbols"] > 40:
        print("UWAGA: bardzo dużo różnych figur — możliwe złe położenie siatki albo za niski "
              "symbol_threshold. Sprawdź: python -m hotfun symbols", file=sys.stderr)
    return 0


# ---------------------------------------------------------------- symbols
def cmd_symbols(a) -> int:
    st = Store(a.db)
    cb = st.load_codebook()
    out = Path(a.out)
    tiles = []
    for i in range(len(cb)):
        s = cb.samples[i] if cb.samples[i] is not None else np.zeros((64, 64, 3), np.uint8)
        imwrite(out / f"figura_{i:02d}.png", s)
        tile = cv2.copyMakeBorder(cv2.resize(s, (96, 96)), 0, 24, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(tile, f"{i}  x{cb.counts[i]}", (4, 114), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        tiles.append(tile)
    if tiles:
        per_row = 10
        while len(tiles) % per_row:
            tiles.append(np.full_like(tiles[0], 255))
        sheet = np.vstack([np.hstack(tiles[r:r + per_row]) for r in range(0, len(tiles), per_row)])
        imwrite(out / "_wszystkie_figury.png", sheet)
    print(f"Figur: {len(cb)}. Zapisano do: {out} (podgląd zbiorczy: _wszystkie_figury.png)")
    return 0


# ---------------------------------------------------------------- search
def cmd_search(a) -> int:
    st = Store(a.db)
    meta = st.meta()
    cfg = Config.from_dict(meta["config"])
    cb = st.load_codebook()
    if a.codes:
        codes = np.array([int(v) for v in a.codes.replace(";", ",").replace(" ", ",").split(",") if v], np.int32)
        if len(codes) != 15:
            print("--codes wymaga 15 liczb (ID figur, wierszami)", file=sys.stderr)
            return 2
        q = None
    elif a.frame:
        q = codes_from_frame(imread(a.frame), a.layout, cb, cfg)
        codes = q.codes
    elif a.query:
        img = imread(a.query)
        q = codes_from_layout_image(img, cb, cfg)
        codes = q.codes
        if a.debug:
            x, y, w, h = q.box
            dbg = cv2.copyMakeBorder(img, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=(0, 0, 0))
            from .calibrate import draw_preview as _dp  # noqa
            from .features import cell_boxes, inner
            for b in cell_boxes((x + 20, y + 20, w, h)):
                ix, iy, iw, ih = inner(b, cfg.cell_margin)
                cv2.rectangle(dbg, (ix, iy), (ix + iw, iy + ih), (0, 0, 255), 1)
            imwrite(a.debug, dbg)
    else:
        print("Podaj --query ZRZUT_UKLADU.png, albo --frame KLATKA.png --layout N, albo --codes", file=sys.stderr)
        return 2

    grid = codes.reshape(3, 5)
    print("Rozpoznany układ (ID figur, zobacz: python -m hotfun symbols):")
    for row in grid:
        print("   " + " ".join(f"{v:3d}" for v in row))
    if q is not None and not q.confident:
        bad = [i + 1 for i, d in enumerate(q.distances) if d >= q.threshold]
        print(f"UWAGA: niepewne rozpoznanie figur na pozycjach {bad} (odległości "
              f"{np.round(q.distances[np.array(bad) - 1], 3).tolist()} >= {q.threshold}). "
              "Takiej figury może nie być w indeksie albo zrzut jest źle przycięty (--debug).", file=sys.stderr)

    hits = st.find(codes, min_matches=a.near)
    exact = [h for h in hits if h.matches == 15]
    print(f"\nTrafień 15/15: {len(exact)}" + (f"   (z prawie trafieniami >= {a.near}/15: {len(hits)})" if a.near else ""))
    if hits:
        print(f"{'scena':>7} {'układ':>5} {'od (czas)':>13} {'do (czas)':>13} {'klatka od':>10} {'klatka do':>10} {'zgodne':>6}")
        for h in hits[: a.limit]:
            print(f"{h.scene:7d} {h.layout:5d} {fmt_time(h.t_start):>13} {fmt_time(h.t_end):>13} "
                  f"{h.frame_start:10d} {h.frame_end:10d} {h.matches:4d}/15")
        if len(hits) > a.limit:
            print(f"... i {len(hits) - a.limit} więcej (użyj --limit lub --csv)")
    rows = [{"scena": h.scene, "uklad": h.layout, "czas_od": fmt_time(h.t_start), "czas_do": fmt_time(h.t_end),
             "sekunda_od": round(h.t_start, 3), "klatka_od": h.frame_start, "klatka_do": h.frame_end,
             "zgodne_figury": h.matches} for h in hits]
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["scena"], delimiter=";")
            w.writeheader()
            w.writerows(rows)
        print(f"Zapisano CSV: {a.csv}")
    if a.json:
        Path(a.json).write_text(json.dumps({"uklad": grid.tolist(), "wyniki": rows}, indent=2, ensure_ascii=False),
                                encoding="utf-8")
    return 0 if exact or (a.near and hits) else 1


# ---------------------------------------------------------------- frame / info
def cmd_frame(a) -> int:
    frame = read_frame(a.video, parse_time(a.at))
    if a.config:
        frame = draw_preview(frame, Config.load(a.config))
    imwrite(a.out, frame)
    print(f"Zapisano klatkę {a.at} -> {a.out}")
    return 0


def cmd_sample(a) -> int:
    """Wycina krótki fragment bez ponownego kodowania + kilka pełnych klatek PNG (do przesłania)."""
    import subprocess
    from .video import ffmpeg_exe
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    start = parse_time(a.at)
    clip = out / "probka.mp4"
    subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-nostdin", "-ss", f"{start:.3f}", "-i", a.video,
                    "-t", f"{a.duration:.3f}", "-map", "0:v:0", "-c", "copy", str(clip)], check=True)
    for k in range(a.frames):
        t = start + (k + 0.5) * a.duration / a.frames
        imwrite(out / f"klatka_{k + 1}.png", read_frame(a.video, t))
    mb = clip.stat().st_size / 1e6
    print(f"Zapisano do {out}: probka.mp4 ({mb:.0f} MB, {a.duration:g} s) i {a.frames} klatek PNG.")
    if mb > 95:
        print("Plik > 95 MB: skróć --duration (np. 30), jeśli chcesz go wysłać przez GitHub.")
    return 0


def cmd_shrink(a) -> int:
    """Zmniejsza plik: rozdzielczość, w której program i tak analizuje obraz (domyślnie szerokość 540
    przy filmie pionowym), bez dźwięku, ta sama liczba klatek/s. Czasy w wynikach zostają identyczne."""
    import subprocess
    from .video import ffmpeg_exe
    info = probe(a.video)
    out = a.out or str(Path(a.video).with_name(Path(a.video).stem + "_maly.mp4"))
    fps = a.fps or info.fps
    if fps < 25:
        print("UWAGA: mniej niż 25 klatek/s grozi pominięciem stron widocznych ~0,2 s.", file=sys.stderr)
    short = min(info.width, info.height)
    vf = [f"fps={fps:g}"] if a.fps else []
    if a.szer and short > a.szer:   # krótszy bok -> a.szer (np. 1080x1920 -> 540x960)
        vf.append(f"scale={'%d:-2' % a.szer if info.width <= info.height else '-2:%d' % a.szer}:flags=area")
    print(f"Oryginał: {info.width}x{info.height} {info.fps:g} kl/s, {fmt_time(info.duration)}. Kodowanie "
          f"(postęp poniżej, dla wielu godzin nagrania to może potrwać ponad godzinę)...")
    cmd = [ffmpeg_exe(), "-v", "error", "-stats", "-y", "-nostdin", "-i", a.video, "-map", "0:v:0"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
            "-metadata", f"comment=hotfun_source_fps={info.fps:g}", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(f"\nGotowe: {out} ({Path(out).stat().st_size / 1e9:.2f} GB, było {Path(a.video).stat().st_size / 1e9:.2f} GB)")
    return 0


def cmd_split(a) -> int:
    """Dzieli plik bez ponownego kodowania na części o rozmiarze ~--size-gb (do przesyłania po kolei)."""
    import subprocess
    from .video import ffmpeg_exe
    info = probe(a.video)
    size_gb = Path(a.video).stat().st_size / 1e9
    seg = a.segment_seconds or max(10.0, info.duration * a.size_gb / size_gb * 0.95)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg_exe(), "-v", "error", "-y", "-nostdin", "-i", a.video, "-map", "0", "-c", "copy",
                    "-f", "segment", "-segment_time", f"{seg:.3f}", "-reset_timestamps", "1",
                    str(out / ("czesc_%03d" + Path(a.video).suffix))], check=True)
    parts = sorted(out.glob("czesc_*"))
    for prt in parts:
        print(f"  {prt.name}  {prt.stat().st_size / 1e9:.2f} GB")
    print(f"Podzielono na {len(parts)} części w {out}. Wysyłaj je po kolei.")
    return 0


# ================================================================ tryb kamery (nagranie telefonem)
PROFILES = Path(__file__).resolve().parent.parent / "profiles"


def machines() -> list[str]:
    """Dostępne maszyny = foldery profili z plikiem profile.json."""
    if not PROFILES.exists():
        return []
    return sorted(p.name for p in PROFILES.iterdir() if (p / "profile.json").exists())


def choose_machine(a, hint: str | None = None) -> str:
    """Maszyna: z --maszyna, z nazwy pliku wideo (np. '... zielona.mp4'), albo pytanie na starcie."""
    ms = machines()
    if getattr(a, "maszyna", None):
        if a.maszyna not in ms:
            raise ValueError(f"Nieznana maszyna '{a.maszyna}'. Dostępne: {', '.join(ms)}")
        return a.maszyna
    if hint:
        found = [m for m in ms if m.lower() in Path(hint).name.lower()]
        if len(found) == 1:
            return found[0]
    if not sys.stdin.isatty():
        raise ValueError(f"Podaj maszynę: --maszyna {'|'.join(ms)}")
    print("Wybierz maszynę:")
    for i, m in enumerate(ms, 1):
        print(f"  {i}) {m}")
    while True:
        ans = input("Numer lub nazwa maszyny: ").strip().lower()
        if ans.isdigit() and 1 <= int(ans) <= len(ms):
            return ms[int(ans) - 1]
        if ans in ms:
            return ans
        print("Nie ma takiej maszyny, spróbuj jeszcze raz.")


def machine_paths(a, hint: str | None = None) -> tuple[str, str, str]:
    """(maszyna, folder profilu, plik bazy)."""
    if getattr(a, "profile", None):
        prof = a.profile
        name = Path(prof).name
    else:
        name = choose_machine(a, hint)
        prof = str(PROFILES / name)
    db = getattr(a, "db", None) or f"gry_{name}.db"
    return name, prof, db

def cmd_cam_index(a) -> int:
    from .cam.index import check_machine, index_video, open_db
    from .cam.status import ConsoleStatus
    status = ConsoleStatus()
    machine, profile, db = machine_paths(a, a.video[0])
    a.profile = profile
    print(f"Maszyna: {machine}   profil: {profile}   baza: {db}")
    if a.nowa:
        open_db(db, new=True).close()
    check_machine(db, machine)
    from .cam.index import index_videos
    total = 0.0
    for n, video in enumerate(a.video, 1):
        info = probe(video)
        total += info.duration
        print(f"[{n}/{len(a.video)}] {video}  {info.width}x{info.height}  {info.fps:g} kl/s  długość {fmt_time(info.duration)}")
    print(f"Wszystkie pliki liczone razem w jednej puli procesów (łącznie {fmt_time(total)} nagrania) -> baza {db}")
    pdirs = None
    if a.save_pages:
        pdirs = [str(Path(a.save_pages) / Path(v).stem) for v in a.video]
    if a.zakres in ("auto", None):
        bnds = None
    elif a.zakres == "brak":
        bnds = [None] * len(a.video)
    else:
        lo, hi = (int(v) for v in a.zakres.replace(" ", "").split("-"))
        bnds = [(min(lo, hi), max(lo, hi))] * len(a.video)
    results = index_videos(a.video, a.profile, db, workers=a.workers, segment_s=a.segment, pages_dirs=pdirs,
                           progress=status, bounds=bnds)
    for video, st in zip(a.video, results):
        if not st["n_pages"]:
            print(f"   BŁĄD: w pliku {video} nie znaleziono ekranu automatu (0 stron). Zapisz klatkę i przyślij ją:\n"
                  f'   py -m hotfun frame "{video}" --at 00:10:00 --out klatka.png', file=sys.stderr)
            continue
        print(f"   {Path(video).name}: stron {st['n_pages']}, gier {st['n_games']} (numery {st['game_min']}–{st['game_max']})"
              + (f", wspólnych z innymi plikami {st['merged_with_existing']}" if st["merged_with_existing"] else ""))
    _print_files(db)
    return 0


def cmd_cam_fix(a) -> int:
    from .cam.index import check_machine
    from .cam.profile import Profile
    from .cam.reels import fix_database
    machine, profile, db = machine_paths(a, None)
    check_machine(db, machine)
    trip = Profile.load(profile).raw.get("reel_triplets")
    if not trip:
        print(f"Profil {profile} nie ma opisu bębnów (reel_triplets).", file=sys.stderr)
        return 2
    st = fix_database(db, trip)
    print(f"Maszyna: {machine}   baza: {db}")
    print(f"Gier: {st['games']}; poprawionych gier: {st['games_changed']} (pól figur: {st['fields_changed']}).")
    print(f"Pól nieczytelnych '?': przed {st['unknown_before']}, po {st['unknown_after']}.")
    return 0


def cmd_cam_gaps(a) -> int:
    from .cam.gaps import fill_gaps
    from .cam.index import check_machine
    machine, profile, db = machine_paths(a, a.video[0])
    print(f"Maszyna: {machine}   profil: {profile}   baza: {db}")
    check_machine(db, machine)
    print("Dogłębne skanowanie luk: każda klatka fragmentów nagrania, w których brakuje numerów gier.")
    st = fill_gaps(db, a.video, profile, workers=a.workers)
    print(f"Odnalezionych i dopisanych gier: {st['filled']} (fragmentów {st['windows']}, {st['seconds'] / 60:.1f} min)."
          f"  Gier w bazie: {st['db_games_total']}")
    _print_files(db)
    return 0


def _print_files(db) -> None:
    from .cam.index import list_videos
    import sqlite3
    vids = list_videos(db)
    con = sqlite3.connect(str(db))
    tot = con.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    con.close()
    print(f"\nBaza {db}: plików {len(vids)}, różnych gier łącznie {tot}")
    for name, gmin, gmax, ng, dur, when in vids:
        print(f"   {gmin}–{gmax}  gier {ng:6d}  {fmt_time(dur)}  {name}")


def cmd_cam_files(a) -> int:
    _, _, a.db = machine_paths(a)
    _print_files(a.db)
    return 0


def _print_grid(codes: str, ref: str | None = None) -> None:
    for r in range(3):
        row = codes[r * 5:(r + 1) * 5]
        if ref:
            row = " ".join(c if (q == "?" or c == "?" or c == q) else f"[{c}]" for c, q in zip(row, ref[r * 5:(r + 1) * 5]))
        else:
            row = " ".join(row)
        print("      " + row)


def cmd_cam_search(a) -> int:
    from .cam.index import db_codes, search
    from .cam.reels import explain, invalid_columns
    _, prof_dir, a.db = machine_paths(a)
    if not Path(a.db).exists():
        print(f"Brak bazy {a.db}. Najpierw zindeksuj film tej maszyny (cam-index).", file=sys.stderr)
        return 2
    from .cam.symbols import codes_to_text, parse_query
    alphabet = db_codes(a.db)
    q = parse_query(a.uklad, alphabet)
    qtxt = codes_to_text(q, alphabet)
    print("Szukany układ:")
    _print_grid(qtxt)
    trip = json.loads((Path(prof_dir) / "profile.json").read_text(encoding="utf-8")).get("reel_triplets") \
        if (Path(prof_dir) / "profile.json").exists() else None
    bad_q = invalid_columns(qtxt, trip)
    if bad_q:
        print("UWAGA: kolumna bębna " + ", ".join(str(r + 1) for r in bad_q) + " wpisanego układu nie może wystąpić na tym "
              "automacie (taśma bębna nie ma takiej trójki figur) — sprawdź zapis tej kolumny.")
    hits = search(a.db, q, limit=a.limit, max_mismatches=a.max_niezgodnych, min_known=a.min_znanych)
    exact = [h for h in hits if h.mismatches == 0]
    print(f"\nIdentycznych (0 niezgodnych figur): {len(exact)}.  Wyników w rankingu: {len(hits)}"
          f" (do {a.max_niezgodnych} niezgodnych).")
    if hits:
        print(f"{'nr gry':>8} {'zgodne':>6} {'niezgodne':>9} {'nieczyt.':>8} {'czas w wideo':>13} {'klatka':>8}  "
              f"{'układ (rozpoznany)':19} plik")
        for h in hits:
            note = explain(qtxt, h.codes, trip)
            print(f"{h.game:8d} {h.matches:4d}/15 {h.mismatches:9d} {h.unknown:8d} {fmt_time(h.t_start):>13} {h.frame:8d}  "
                  f"{h.codes[:5]} {h.codes[5:10]} {h.codes[10:]}  {h.video}" + (f"   [{note}]" if note else ""))
        if not exact and not bad_q and trip and all(explain(qtxt, h.codes, trip).startswith("INNA GRA") for h in hits[:3]):
            print("\nWNIOSEK: tego układu nie ma w bazie. Najbliższe gry różnią się CAŁĄ kolumną, która sama jest poprawną")
            print("pozycją bębna — to inne gry, nie błąd odczytu figur (błąd odczytu dałby kolumnę niemożliwą na bębnie).")
        print("\n[?] = figura nieczytelna w nagraniu (odblask/strzałka), nie liczy się jako niezgodna.")
        print("Szczegóły gry:  python -m hotfun cam-game --db ... --game NUMER --video PLIK")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["nr_gry", "zgodne", "niezgodne", "nieczytelne", "plik", "czas", "sekunda", "klatka", "uklad"])
            for h in hits:
                w.writerow([h.game, h.matches, h.mismatches, h.unknown, h.video, fmt_time(h.t_start), round(h.t_start, 3),
                            h.frame, h.codes])
        print(f"Zapisano CSV: {a.csv}")
    return 0 if exact else 1


def cmd_cam_sequence(a) -> int:
    from .cam.index import db_codes, search_sequence
    from .cam.symbols import codes_to_text, parse_query
    _, _, a.db = machine_paths(a)
    if not Path(a.db).exists():
        print(f"Brak bazy {a.db}. Najpierw zindeksuj film tej maszyny (cam-index).", file=sys.stderr)
        return 2
    alphabet = db_codes(a.db)
    texts = list(a.uklad or [])
    if a.plik:
        for line in Path(a.plik).read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                texts.append(line)
    if len(texts) < 2:
        print("Podaj co najmniej 2 układy (--uklad kilka razy albo --plik z jednym układem w linii).", file=sys.stderr)
        return 2
    qs = [parse_query(t, alphabet) for t in texts]
    dirs = {"rosnaco": (1,), "malejaco": (-1,), "oba": (1, -1)}[a.kierunek]
    print(f"Szukany ciąg {len(qs)} kolejnych układów (kierunek numeracji: {a.kierunek}):")
    for i, q in enumerate(qs, 1):
        t = codes_to_text(q, alphabet)
        print(f"   {i}. {t[:5]} {t[5:10]} {t[10:]}")
    hits = search_sequence(a.db, qs, max_mismatches=a.max_niezgodnych, directions=dirs, limit=a.limit)
    print(f"\nZnalezionych ciągów: {len(hits)}")
    for r, h in enumerate(hits, 1):
        total = 15 * len(qs)
        print(f"\n#{r}  pierwsza gra {h.first_game}  zgodne {h.matches}/{total}, niezgodne {h.mismatches}, nieczytelne {h.unknown}"
              + (f", brak w bazie {h.missing}" if h.missing else "") + f"  | {h.video} {fmt_time(h.t_start)}")
        for (g, codes, m, x, u), t in zip(h.per_layout, texts):
            if codes is None:
                print(f"     {g}: (brak w bazie)")
            else:
                print(f"     {g}: {codes[:5]} {codes[5:10]} {codes[10:]}   zgodne {m}, niezgodne {x}, nieczyt. {u}")
    return 0 if hits else 1


def cmd_cam_game(a) -> int:
    from .cam.index import game_info
    _, a.profile, a.db = machine_paths(a)
    r = game_info(a.db, a.game)
    if not r:
        print(f"Brak gry {a.game} w indeksie.", file=sys.stderr)
        return 1
    game, codes, page, pos, ts, te, frame, n_obs, dcost, vpath, vname = r
    print(f"Gra {game}: plik {vname}, pozycja {pos} (1-9), wideo {fmt_time(ts)}–{fmt_time(te)}, klatka {frame}, "
          f"widziana {n_obs}x")
    _print_grid(codes)
    if not a.video and a.out and vpath and Path(vpath).exists():
        a.video = vpath
    elif not a.video and a.out:
        print(f"Plik wideo z bazy ({vpath}) nie istnieje na tym komputerze — podaj go: --video \"{vname}\"",
              file=sys.stderr)
    if a.video:
        import sqlite3
        from .cam.locate import locate_page
        from .cam.profile import Profile
        prof = Profile.load(a.profile)
        con = sqlite3.connect(str(a.db))
        pg = con.execute("SELECT t_start, t_end, base FROM pages WHERE id=?", (page,)).fetchone()
        con.close()
        p0, p1, base = pg if pg and pg[2] is not None else (ts, te, game - pos + 1)
        canvas, cost, exact = locate_page(a.video, prof, base, p0, p1)
        out = a.out or f"gra_{game}.png"
        if canvas is not None:
            cells = prof.cells[pos - 1]
            x0, y0 = cells.min(0) - prof.cell_size * 0.7
            x1, y1 = cells.max(0) + prof.cell_size * 0.7
            cv2.rectangle(canvas, (int(x0), int(y0)), (int(x1), int(y1)), (0, 0, 255), 3)
            for (x, y), ch in zip(cells, codes):
                cv2.putText(canvas, ch, (int(x) - 8, int(y) + 8), 0, 0.8, (0, 0, 0), 5)
                cv2.putText(canvas, ch, (int(x) - 8, int(y) + 8), 0, 0.8, (0, 255, 255), 2)
            imwrite(out, canvas)
            if not exact:
                print("UWAGA: na podglądzie nie udało się jednoznacznie odczytać numerów — sprawdź numer pod układem.",
                      file=sys.stderr)
        else:
            imwrite(out, read_frame(a.video, (ts + te) / 2))
            print("UWAGA: nie udało się dopasować ekranu — zapisano surową klatkę.", file=sys.stderr)
        print(f"Zapisano podgląd: {out}")
    return 0


def sqlite3_meta(db):
    import sqlite3
    con = sqlite3.connect(str(db))
    rows = con.execute("SELECT key, value FROM meta").fetchall()
    con.close()
    return rows


def cmd_cam_merge(a) -> int:
    from .cam.index import merge_databases
    _, _, a.db = machine_paths(a)
    for src in a.zrodla:
        if Path(src).resolve() == Path(a.db).resolve():
            print(f"Pomijam {src}: to ta sama baza.", file=sys.stderr)
            continue
        st = merge_databases(a.db, src)
        print(f"Dołączono {src} do {a.db}: nowych gier {st['added']}, wspólnych (scalonych) {st['merged']}, "
              f"razem w bazie {st['total']}.")
    _print_files(a.db)
    return 0


def cmd_legend(a) -> int:
    from .cam.profile import Profile
    name = choose_machine(a)
    sy = Profile.load(PROFILES / name).symbols
    print(f"Kody figur — maszyna {name} (wpisuj 15 znaków: 3 wiersze po 5, odstępy i '/' dowolne, '?' = dowolna):")
    for k, v in sy.items():
        print(f"   {k}  {v}")
    leg = PROFILES / name / "legenda.png"
    if leg.exists():
        print(f"Obrazki figur: {leg}")
    return 0


def cmd_info(a) -> int:
    st = Store(a.db)
    m = st.meta()
    print(f"Wideo:   {m.get('video')}")
    print(f"Długość: {fmt_time(m.get('duration', 0))}  {m.get('width')}x{m.get('height')}  {m.get('fps')} kl/s")
    print(f"Scen: {m.get('n_scenes')}  figur: {m.get('n_symbols')}  indeks z: {m.get('indexed_at')} "
          f"(trwał {fmt_time(m.get('index_seconds', 0))})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m hotfun", description="Hot Fun Finder — szukanie układów 5x3 w nagraniu.")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("calibrate", help="wskaż położenie 9 układów na klatce")
    c.add_argument("--image", help="zrzut pełnej klatki (rozdzielczość nagrania)")
    c.add_argument("--video", help="albo plik wideo ...")
    c.add_argument("--at", default="0", help="... i czas klatki, np. 00:12:30")
    c.add_argument("--save-frame", help="zapisz pobraną z wideo klatkę")
    c.add_argument("--grid", help="bez myszy: prostokąt całej siatki x,y,szer,wys")
    c.add_argument("--layout-size", help="bez myszy: rozmiar jednego układu szer,wys")
    c.add_argument("--layouts", help="bez myszy: 9 prostokątów 'x,y,w,h;x,y,w,h;...'")
    c.add_argument("--keep-thresholds", action="store_true", help="zachowaj progi z istniejącego --out")
    c.add_argument("--out", default="config.json")
    c.set_defaults(func=cmd_calibrate)

    i = sub.add_parser("index", help="przeanalizuj całe wideo (raz) i zbuduj indeks")
    i.add_argument("video")
    i.add_argument("--config", default="config.json")
    i.add_argument("--db", help="plik indeksu (domyślnie <wideo>.hotfun.db)")
    i.add_argument("--workers", type=int, help="liczba procesów (domyślnie rdzenie-1)")
    i.add_argument("--sample-fps", type=float, help="próbek na sekundę (domyślnie z configu: 5)")
    i.add_argument("--segment", type=float, default=300.0, help="długość odcinka na proces [s]")
    i.set_defaults(func=cmd_index)

    s = sub.add_parser("symbols", help="eksportuj obrazki rozpoznanych figur")
    s.add_argument("--db", required=True)
    s.add_argument("--out", default="figury")
    s.set_defaults(func=cmd_symbols)

    q = sub.add_parser("search", help="znajdź układ w indeksie")
    q.add_argument("--db", required=True)
    q.add_argument("--query", help="zrzut jednego układu 5x3")
    q.add_argument("--frame", help="albo zrzut pełnej klatki ...")
    q.add_argument("--layout", type=int, default=1, help="... i numer układu 1-9")
    q.add_argument("--codes", help="albo 15 ID figur, np. '0,0,3,1,2, 4,4,1,0,0, 2,2,2,3,1'")
    q.add_argument("--near", type=int, help="pokaż też prawie trafienia (min. zgodnych figur, np. 14)")
    q.add_argument("--limit", type=int, default=50)
    q.add_argument("--csv", help="zapisz wyniki do CSV (Excel)")
    q.add_argument("--json", help="zapisz wyniki do JSON")
    q.add_argument("--debug", help="zapisz obraz z dopasowanymi komórkami zapytania")
    q.set_defaults(func=cmd_search)

    f = sub.add_parser("frame", help="zapisz klatkę z wideo (np. by obejrzeć trafienie)")
    f.add_argument("video")
    f.add_argument("--at", required=True)
    f.add_argument("--out", default="klatka.png")
    f.add_argument("--config", help="nanieś siatkę z configu")
    f.set_defaults(func=cmd_frame)

    sm = sub.add_parser("sample", help="wytnij krótki fragment + klatki PNG (do przesłania/strojenia)")
    sm.add_argument("video")
    sm.add_argument("--at", default="0", help="początek, np. 00:10:00")
    sm.add_argument("--duration", type=float, default=60.0, help="długość w sekundach")
    sm.add_argument("--frames", type=int, default=3, help="ile pełnych klatek PNG zapisać")
    sm.add_argument("--out", default="probka")
    sm.set_defaults(func=cmd_sample)

    sh = sub.add_parser("shrink", help="zmniejsz plik (rozdzielczość analizy 540, bez dźwięku)")
    sh.add_argument("video")
    sh.add_argument("--out", help="plik wynikowy (domyślnie <nazwa>_maly.mp4)")
    sh.add_argument("--fps", type=float, help="kl/s pliku wynikowego (domyślnie jak w oryginale; nie mniej niż 25)")
    sh.add_argument("--szer", type=int, default=540, help="krótszy bok obrazu w pikselach (domyślnie 540; 0 = bez zmian)")
    sh.add_argument("--crf", type=int, default=22, help="jakość: mniej = lepiej i większy plik (domyślnie 22)")
    sh.set_defaults(func=cmd_shrink)

    sp = sub.add_parser("split", help="podziel plik na części bez utraty jakości")
    sp.add_argument("video")
    sp.add_argument("--size-gb", type=float, default=7.0, help="przybliżony rozmiar części (domyślnie 7 GB)")
    sp.add_argument("--segment-seconds", type=float, help=argparse.SUPPRESS)
    sp.add_argument("--out", default="czesci")
    sp.set_defaults(func=cmd_split)

    ci = sub.add_parser("cam-index", help="[telefon] zindeksuj nagranie automatu: numery gier + figury")
    ci.add_argument("video", nargs="+", help="jeden lub wiele plików wideo (każdy to inny zakres gier)")
    ci.add_argument("--maszyna", help="zielona / czerwona (domyślnie z nazwy pliku albo pytanie)")
    ci.add_argument("--profile", help="folder profilu (zamiast --maszyna)")
    ci.add_argument("--db", help="baza gier maszyny (domyślnie gry_<maszyna>.db; pliki są do niej dopisywane)")
    ci.add_argument("--nowa", action="store_true", help="zacznij bazę od zera")
    ci.add_argument("--zakres", default="auto",
                    help="zakres numerów gier: 'auto' = z nazwy pliku (np. 400-250 -> 250000-400000), 'brak', albo np. 250000-400000")
    ci.add_argument("--workers", type=int, help="liczba procesów (domyślnie 1,5 x wątki CPU, w granicach wolnego RAM)")
    ci.add_argument("--segment", type=float, help="długość odcinka [s] (domyślnie dobierana automatycznie)")
    ci.add_argument("--save-pages", help="zapisz wyprostowane obrazy stron do folderu (kontrola)")
    ci.set_defaults(func=cmd_cam_index)

    cl = sub.add_parser("cam-luki", help="[telefon] dogłębnie przeskanuj luki w numeracji (każda klatka) i uzupełnij bazę")
    cl.add_argument("video", nargs="+", help="pliki wideo już zindeksowane w bazie")
    cl.add_argument("--maszyna", help="zielona / czerwona / blazing (domyślnie z nazwy pliku albo pytanie)")
    cl.add_argument("--profile", help="folder profilu (zamiast --maszyna)")
    cl.add_argument("--db", help="baza gier maszyny (domyślnie gry_<maszyna>.db)")
    cl.add_argument("--workers", type=int, help="liczba procesów")
    cl.set_defaults(func=cmd_cam_gaps)

    cp = sub.add_parser("cam-popraw", help="[telefon] popraw figury w bazie według budowy bębnów (cytryna/pomarańcza itd.)")
    cp.add_argument("--maszyna", help="zielona / czerwona / blazing")
    cp.add_argument("--profile", help="folder profilu (zamiast --maszyna)")
    cp.add_argument("--db", help="baza gier maszyny (domyślnie gry_<maszyna>.db)")
    cp.set_defaults(func=cmd_cam_fix)

    cs = sub.add_parser("cam-search", help="[telefon] znajdź układ wpisany kodami figur")
    cs.add_argument("--maszyna", help="zielona / czerwona (domyślnie pytanie)")
    cs.add_argument("--db", help="baza gier (domyślnie gry_<maszyna>.db)")
    cs.add_argument("--uklad", required=True, help="15 kodów, np. 'S2PZZ 2PR13 A3WPP' (patrz: legend)")
    cs.add_argument("--limit", type=int, default=0, help="maks. liczba wyników (domyślnie 0 = wszystkie)")
    cs.add_argument("--max-niezgodnych", type=int, default=3, help="pokaż wyniki z maks. tyloma niezgodnymi figurami")
    cs.add_argument("--min-znanych", type=int, default=10,
                    help="pomijaj gry, w których odczytano mniej figur (domyślnie 10 z 15)")
    cs.add_argument("--csv", help="zapisz wyniki do CSV")
    cs.set_defaults(func=cmd_cam_search)

    cq = sub.add_parser("cam-ciag", help="[telefon] znajdź CIĄG kolejnych układów (pewne przy słabych kadrach)")
    cq.add_argument("--maszyna", help="zielona / czerwona / blazing (domyślnie pytanie)")
    cq.add_argument("--db", help="baza gier (domyślnie gry_<maszyna>.db)")
    cq.add_argument("--uklad", action="append", help="kolejny układ (15 kodów); podaj opcję kilka razy, w kolejności")
    cq.add_argument("--plik", help="plik tekstowy: jeden układ w linii, w kolejności")
    cq.add_argument("--kierunek", choices=["rosnaco", "malejaco", "oba"], default="rosnaco",
                    help="czy kolejne układy mają numery rosnące (domyślnie), malejące, czy sprawdzić oba")
    cq.add_argument("--max-niezgodnych", type=int, help="łączna liczba niezgodnych figur (domyślnie 2 na układ)")
    cq.add_argument("--limit", type=int, default=0, help="maks. liczba wyników (domyślnie 0 = wszystkie)")
    cq.set_defaults(func=cmd_cam_sequence)

    cg = sub.add_parser("cam-game", help="[telefon] pokaż grę o danym numerze (+ podgląd klatki)")
    cg.add_argument("--maszyna", help="zielona / czerwona (domyślnie pytanie)")
    cg.add_argument("--db", help="baza gier (domyślnie gry_<maszyna>.db)")
    cg.add_argument("--game", type=int, required=True)
    cg.add_argument("--video", help="plik wideo (domyślnie ten zapisany w bazie), by zapisać podgląd")
    cg.add_argument("--profile", help="folder profilu (zamiast --maszyna)")
    cg.add_argument("--out", help="plik podglądu (domyślnie gra_<nr>.png)")
    cg.set_defaults(func=cmd_cam_game)

    cf = sub.add_parser("cam-pliki", help="[telefon] jakie pliki i zakresy numerów są w bazie")
    cf.add_argument("--maszyna", help="zielona / czerwona (domyślnie pytanie)")
    cf.add_argument("--db", help="baza gier (domyślnie gry_<maszyna>.db)")
    cf.set_defaults(func=cmd_cam_files)

    cm = sub.add_parser("cam-polacz", help="[telefon] dołącz bazę z innego komputera do swojej bazy tej maszyny")
    cm.add_argument("zrodla", nargs="+", help="plik(i) bazy do dołączenia, np. gry_czerwona_pc2.db")
    cm.add_argument("--maszyna", help="zielona / czerwona (domyślnie pytanie)")
    cm.add_argument("--db", help="baza docelowa (domyślnie gry_<maszyna>.db)")
    cm.set_defaults(func=cmd_cam_merge)

    lg = sub.add_parser("legend", help="[telefon] kody figur do wpisywania")
    lg.add_argument("--maszyna", help="zielona / czerwona")
    lg.set_defaults(func=cmd_legend)

    n = sub.add_parser("info", help="informacje o indeksie")
    n.add_argument("--db", required=True)
    n.set_defaults(func=cmd_info)
    return p


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.func(a)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"BŁĄD: {e}", file=sys.stderr)
        return 2
