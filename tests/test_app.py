"""Runs the whole Streamlit screen in-process with the offline stub: no network, no server."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_screen_renders_the_stub_plan(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Expected road load near the venue" in text
    assert "Your timeline" in text and "Sources" in text
    assert any("Demo stub" in w.value for w in at.warning)


def test_second_option_is_compared_with_the_first(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert "Compare two options" not in " ".join(m.value for m in at.markdown)   # one plan works as before

    at.button[1].click().run()                                                  # "Build Option B"
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Compare two options" in text and "Why the parking recommendation changes" in text
    assert "Leave by" in text and "Full plan: Option A" in text
    assert any("does not reserve parking" in c.value for c in at.caption)
    assert any("Demo stub" in w.value for w in at.warning)

    at.radio(key="preferred").set_value("Option B").run()
    assert not at.exception
    assert "Full plan: Option B" in " ".join(m.value for m in at.markdown)
