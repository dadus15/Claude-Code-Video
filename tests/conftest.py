import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import synth  # noqa: E402
from hotfun.config import Config  # noqa: E402


@pytest.fixture
def cfg() -> Config:
    return Config(layouts=synth.layout_boxes())


@pytest.fixture(scope="session")
def planted_codes():
    import numpy as np
    return np.array([3, 3, 3, 0, 1,
                     7, 2, 2, 4, 5,
                     6, 6, 0, 1, 3])


@pytest.fixture(scope="session")
def synth_video(tmp_path_factory, planted_codes):
    path = tmp_path_factory.mktemp("video") / "hotfun.mp4"
    # układ wstawiony w stopie nr 2 (układ 5 -> indeks 4) i nr 5 (układ 9 -> indeks 8)
    return synth.make_video(str(path), n_stops=7, planted={2: (4, planted_codes), 5: (8, planted_codes)})
