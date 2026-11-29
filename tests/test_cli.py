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
