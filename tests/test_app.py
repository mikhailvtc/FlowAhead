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
