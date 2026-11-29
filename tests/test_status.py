import io

from hotfun.cam.status import ConsoleStatus, fmt_hms


def test_fmt_hms():
    assert fmt_hms(75) == "1:15" and fmt_hms(3725) == "1:02:05"


def test_status_progress_milestones_and_range():
    out = io.StringIO()
    st = ConsoleStatus(stream=out, min_interval=0)
    st({"type": "start", "duration": 100.0, "workers": 2, "segments": 2})
    st({"type": "segment", "seg": 0, "done_s": 12.0, "pages": 30, "last_game": 150000})
    st({"type": "segment", "seg": 1, "done_s": 10.0, "pages": 25, "last_game": 150500})
    text = out.getvalue()
    assert "Start: 2 odcinków na 2 procesach" in text
    assert "10%" in text and "20%" in text and "30%" not in text
    assert st.pages == 55 and st.done_s == 22.0
    assert "nr 150000–150508" in st.line()
    st({"type": "phase", "text": "Zapis"})
    st({"type": "done"})
    assert out.getvalue().endswith("\n")
