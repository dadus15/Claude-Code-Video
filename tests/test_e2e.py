import cv2
import numpy as np
import pytest

import synth
from hotfun.indexer import index_video
from hotfun.query import codes_from_frame, codes_from_layout_image
from hotfun.store import Store
from hotfun.video import iter_samples, probe


# ---------- T5 czytnik wideo ----------
def test_probe_and_samples(synth_video):
    info = probe(synth_video.path)
    assert info.fps == pytest.approx(25.0)
    assert info.width == synth.FRAME_W and info.height == synth.FRAME_H
    n_frames = 7 * (25 + 40) + 25
    assert info.duration == pytest.approx(n_frames / 25.0, abs=0.1)
    samples = list(iter_samples(synth_video.path, (70, 30, 820, 480), sample_fps=5, start=2.0, duration=2.0))
    assert len(samples) == 10
    assert samples[0][0] == pytest.approx(2.0) and samples[1][0] == pytest.approx(2.2)
    assert samples[0][1].shape == (480, 820, 3)


# ---------- T7 indekser (E2E) ----------
@pytest.fixture(scope="module")
def indexed(synth_video, tmp_path_factory):
    import conftest  # noqa
    from hotfun.config import Config
    cfg = Config(layouts=synth.layout_boxes())
    db = tmp_path_factory.mktemp("db") / "idx.db"
    # małe odcinki -> wymusza scalanie scen na granicach i scalanie słowników
    index_video(synth_video.path, cfg, db, workers=2, segment_s=6.0)
    return cfg, db


def test_index_finds_every_stop(indexed, synth_video):
    cfg, db = indexed
    st = Store(db)
    scenes = st.scenes()
    assert len(scenes) == len(synth_video.stops)
    for (t0, t1), sc in zip(synth_video.stops, scenes):
        assert abs(sc.t_start - t0) <= 0.21 and abs(sc.t_end - t1) <= 0.21
    # rozpoznane kody muszą odtwarzać prawdę z dokładnością do permutacji ID figur
    codes = st.scene_codes()
    truth = np.stack(synth_video.scenes)
    mapping = {}
    for a, b in zip(codes.reshape(-1), truth.reshape(-1)):
        assert mapping.setdefault(int(a), int(b)) == int(b)
    assert len(st.load_codebook()) == synth.N_SYMBOLS


def test_search_by_layout_screenshot(indexed, synth_video, planted_codes):
    cfg, db = indexed
    st = Store(db)
    # zrzut jednego układu z nagrania, z niedokładnym przycięciem (+4 px tła z lewej, -3 px z dołu)
    frame = synth.render_scene(synth_video.scenes[2])
    x, y, w, h = cfg.layouts[4]
    crop = frame[y:y + h - 3, x - 4:x + w]
    q = codes_from_layout_image(crop, st.load_codebook(), cfg)
    hits = st.find(q.codes)
    assert [(h.scene, h.layout) for h in hits] == [(3, 5), (6, 9)]
    t0 = synth_video.stops[2][0]
    assert abs(hits[0].t_start - t0) <= 0.21
    assert hits[0].frame_start == round(hits[0].t_start * 25)


def test_search_from_full_frame(indexed, synth_video):
    cfg, db = indexed
    st = Store(db)
    frame = synth.render_scene(synth_video.scenes[4])
    q = codes_from_frame(frame, 7, st.load_codebook(), cfg)
    hits = st.find(q.codes)
    assert (5, 7) in [(h.scene, h.layout) for h in hits]


def test_search_scaled_screenshot(indexed, synth_video):
    cfg, db = indexed
    st = Store(db)
    frame = synth.render_scene(synth_video.scenes[5])
    x, y, w, h = cfg.layouts[8]
    crop = cv2.resize(frame[y:y + h, x:x + w], None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    q = codes_from_layout_image(crop, st.load_codebook(), cfg)
    assert (6, 9) in [(h.scene, h.layout) for h in st.find(q.codes)]
