import cv2
import numpy as np
import pytest

import synth
from hotfun.codebook import Codebook
from hotfun.config import Config, layouts_from_grid
from hotfun.features import cell_boxes, scene_features
from hotfun.stability import SceneDetector
from hotfun.store import Store


# ---------- T1 geometria ----------
def test_layouts_from_grid_matches_synthetic_boxes():
    boxes = layouts_from_grid(synth.GRID_X, synth.GRID_Y,
                              3 * synth.LAYOUT_W + 2 * synth.GAP_X, 3 * synth.LAYOUT_H + 2 * synth.GAP_Y,
                              synth.LAYOUT_W, synth.LAYOUT_H)
    assert boxes == synth.layout_boxes()


def test_cell_boxes_cover_layout_row_major():
    cells = cell_boxes((100, 50, 250, 150))
    assert len(cells) == 15
    assert cells[0] == (100, 50, 50, 50)
    assert cells[4] == (300, 50, 50, 50)   # prawy górny
    assert cells[5] == (100, 100, 50, 50)  # początek 2. wiersza
    assert cells[14] == (300, 150, 50, 50)


def test_config_roundtrip(tmp_path, cfg):
    p = tmp_path / "c.json"
    cfg.save(p)
    assert Config.load(p) == cfg


def test_config_requires_nine_layouts():
    with pytest.raises(ValueError):
        Config(layouts=[(0, 0, 10, 10)] * 8)


# ---------- T2 cechy ----------
def _jpeg(img, q=40):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def test_same_symbol_close_different_symbols_far(cfg):
    rng = np.random.default_rng(1)
    scene = rng.integers(0, synth.N_SYMBOLS, size=(9, 15))
    frame = synth.render_scene(scene)
    f1 = scene_features(frame, cfg)
    f2 = scene_features(_jpeg(frame), cfg)
    assert f1.shape == (9, 15, cfg.feature_size ** 2 * 3)
    same = np.abs(f1 - f2).mean(axis=2)
    assert same.max() < cfg.symbol_threshold / 2
    # różne figury -> daleko
    flat, codes = f1.reshape(-1, f1.shape[2]), scene.reshape(-1)
    for a in range(synth.N_SYMBOLS):
        for b in range(a + 1, synth.N_SYMBOLS):
            ia, ib = np.where(codes == a)[0], np.where(codes == b)[0]
            if len(ia) and len(ib):
                assert np.abs(flat[ia[0]] - flat[ib[0]]).mean() > cfg.symbol_threshold * 1.5


# ---------- T3 codebook ----------
def test_codebook_assigns_consistent_ids():
    cb = Codebook(threshold=0.05)
    a, b = np.zeros(12, np.float32), np.ones(12, np.float32)
    ids = cb.assign(np.stack([a, b, a + 0.01, b - 0.02]))
    assert list(ids) == [0, 1, 0, 1]
    assert len(cb) == 2


def test_codebook_merge_maps_ids():
    a, b, c = (np.full(12, v, np.float32) for v in (0.0, 0.5, 1.0))
    g, w = Codebook(0.05), Codebook(0.05)
    g.assign(np.stack([a, b]))
    w.assign(np.stack([c, a]))       # lokalnie: c=0, a=1
    mapping = g.merge(w)
    assert list(mapping) == [2, 0]   # c -> nowe 2, a -> 0
    assert len(g) == 3


def test_codebook_nearest_does_not_grow():
    cb = Codebook(0.05)
    cb.assign(np.stack([np.zeros(4, np.float32), np.ones(4, np.float32)]))
    ids, d = cb.nearest(np.full((1, 4), 0.9, np.float32))
    assert ids[0] == 1 and len(cb) == 2 and d[0] == pytest.approx(0.1, abs=1e-6)


# ---------- T4 detektor stabilności ----------
def test_scene_detector_finds_stops():
    rng = np.random.default_rng(0)
    det = SceneDetector(stable_threshold=0.03, min_stable=2)
    scenes, t = [], 0.0
    truth = []
    for s in range(3):
        for _ in range(4):                     # spin: losowe cechy
            scenes += det.push(t, rng.random((9, 15, 8)).astype(np.float32))
            t += 0.2
        still = rng.random((9, 15, 8)).astype(np.float32)
        start = t
        for _ in range(6):                     # stop: te same cechy + szum
            scenes += det.push(t, still + rng.normal(0, 0.003, still.shape).astype(np.float32))
            t += 0.2
        truth.append((start, t - 0.2))
    scenes += det.flush()
    assert len(scenes) == 3
    for sc, (a, b) in zip(scenes, truth):
        assert sc.t_start == pytest.approx(a) and sc.t_end == pytest.approx(b)


def test_scene_detector_ignores_single_still_sample():
    det = SceneDetector(stable_threshold=0.03, min_stable=2)
    rng = np.random.default_rng(0)
    out = []
    for i in range(10):
        out += det.push(i * 0.2, rng.random((9, 15, 8)).astype(np.float32))
    assert out + det.flush() == []


# ---------- T6 magazyn ----------
def test_store_exact_and_near(tmp_path):
    st = Store(tmp_path / "i.db", create=True)
    cb = Codebook(0.05)
    cb.assign(np.eye(4, dtype=np.float32))
    st.save_symbols(cb)
    codes = np.zeros((2, 9, 15), np.int32)
    codes[1, 3] = np.arange(15) % 4
    st.save_scenes([(1.0, 2.0, 25, 50), (5.0, 6.0, 125, 150)], codes, fps=25.0)
    st.set_meta({"video": "x.mp4"})
    hits = st.find(np.arange(15) % 4)
    assert [(h.scene, h.layout) for h in hits] == [(2, 4)]
    assert hits[0].t_start == 5.0 and hits[0].frame_start == 125 and hits[0].matches == 15
    q = np.arange(15) % 4
    q[0] = 3
    assert st.find(q) == []
    near = st.find(q, min_matches=14)
    assert [(h.scene, h.layout, h.matches) for h in near] == [(2, 4, 14)]
    st.close()
    st2 = Store(tmp_path / "i.db")
    assert len(st2.load_codebook()) == 4 and st2.meta()["video"] == "x.mp4"
