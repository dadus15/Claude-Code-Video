import numpy as np

import synth
from hotfun.cli import fmt_time, main, parse_time
from hotfun.imageio import imwrite


def test_time_parsing_roundtrip():
    assert parse_time("01:02:03.5") == 3723.5
    assert parse_time("02:03") == 123
    assert parse_time("12,25") == 12.25
    assert fmt_time(3723.5) == "01:02:03.500"


def test_cli_full_flow(tmp_path, synth_video, planted_codes, capsys):
    cfgp = tmp_path / "konfig ąę.json"   # polskie znaki w ścieżce
    frame = tmp_path / "klatka ś.png"
    assert main(["calibrate", "--video", synth_video.path, "--at", "1.5", "--save-frame", str(frame),
                 "--grid", f"{synth.GRID_X},{synth.GRID_Y},{3 * synth.LAYOUT_W + 2 * synth.GAP_X},"
                           f"{3 * synth.LAYOUT_H + 2 * synth.GAP_Y}",
                 "--layout-size", f"{synth.LAYOUT_W},{synth.LAYOUT_H}", "--out", str(cfgp)]) == 0
    assert cfgp.with_suffix(".preview.png").exists()
    db = tmp_path / "idx.db"
    assert main(["index", synth_video.path, "--config", str(cfgp), "--db", str(db), "--workers", "1"]) == 0
    assert main(["symbols", "--db", str(db), "--out", str(tmp_path / "figury")]) == 0
    assert (tmp_path / "figury" / "_wszystkie_figury.png").exists()

    x, y, w, h = synth.layout_boxes()[4]
    q = tmp_path / "układ.png"
    imwrite(q, synth.render_scene(synth_video.scenes[2])[y - 2:y + h + 3, x + 2:x + w + 1])
    capsys.readouterr()
    csvp = tmp_path / "wyniki.csv"
    assert main(["search", "--db", str(db), "--query", str(q), "--csv", str(csvp)]) == 0
    out = capsys.readouterr().out
    assert "Trafień 15/15: 2" in out
    lines = csvp.read_text(encoding="utf-8-sig").splitlines()
    assert lines[1].startswith("3;5;") and lines[2].startswith("6;9;")
    # układ, którego nie ma -> kod wyjścia 1
    other = np.zeros((9, 15), int)
    imwrite(q, synth.render_scene(other)[y:y + h, x:x + w])
    assert main(["search", "--db", str(db), "--query", str(q), "--near", "14"]) == 1


def test_sample_command(tmp_path, synth_video):
    out = tmp_path / "próbka"
    assert main(["sample", synth_video.path, "--at", "2", "--duration", "5", "--frames", "2", "--out", str(out)]) == 0
    assert (out / "probka.mp4").stat().st_size > 0
    assert (out / "klatka_1.png").exists() and (out / "klatka_2.png").exists()


def test_shrink_keeps_times_and_original_frame_numbers(tmp_path, synth_video, planted_codes):
    small = tmp_path / "mały.mp4"
    assert main(["shrink", synth_video.path, "--out", str(small), "--fps", "10", "--szer", "0"]) == 0
    from hotfun.video import probe
    info = probe(str(small))
    assert info.fps == 10 and info.source_fps == 25
    cfgp = tmp_path / "c.json"
    from hotfun.config import Config
    Config(layouts=synth.layout_boxes()).save(cfgp)
    db = tmp_path / "m.db"
    assert main(["index", str(small), "--config", str(cfgp), "--db", str(db), "--workers", "1"]) == 0
    from hotfun.query import codes_from_frame
    from hotfun.store import Store
    st = Store(db)
    q = codes_from_frame(synth.render_scene(synth_video.scenes[2]), 5, st.load_codebook(), Config.load(cfgp))
    hits = st.find(q.codes)
    assert [(h.scene, h.layout) for h in hits] == [(3, 5), (6, 9)]
    t0 = synth_video.stops[2][0]
    assert abs(hits[0].t_start - t0) <= 0.21
    assert abs(hits[0].frame_start - t0 * 25) <= 6   # numer klatki ORYGINAŁU (25 kl/s)


def test_split_parts_rejoin(tmp_path, synth_video):
    out = tmp_path / "części"
    assert main(["split", synth_video.path, "--segment-seconds", "6", "--out", str(out)]) == 0
    parts = sorted(out.glob("czesc_*.mp4"))
    assert len(parts) >= 3
    from hotfun.video import probe
    total = sum(probe(str(p)).duration for p in parts)
    assert abs(total - probe(synth_video.path).duration) < 0.2


def test_shrink_defaults_scale_portrait_keep_fps(tmp_path):
    import subprocess
    src = tmp_path / "pion.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=30:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)
    out = tmp_path / "maly.mp4"
    assert main(["shrink", str(src), "--out", str(out)]) == 0
    from hotfun.video import probe
    info = probe(str(out))
    assert (info.width, info.height) == (540, 960) and info.fps == 30


def test_probe_handles_phone_rotation(tmp_path):
    """Telefon zapisuje obraz poziomo + "obróć o 90°": wymiary mają być po obrocie (jak dekoduje ffmpeg)."""
    import subprocess
    land = tmp_path / "poziomo.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(land)], check=True)
    rot = tmp_path / "obrocony.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-display_rotation:v:0", "-90", "-i", str(land), "-c", "copy",
                    str(rot)], check=True)
    from hotfun.video import iter_samples, probe
    info = probe(str(rot))
    assert (info.width, info.height, info.rotation) == (180, 320, 270)
    t, frame = next(iter(iter_samples(str(rot), (0, 0, info.width, info.height), 5)))
    assert frame.shape == (320, 180, 3)
