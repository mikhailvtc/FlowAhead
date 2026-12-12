"""Runs the phone screen (mobile.py) in-process with the offline stub: no network, no server."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _screen(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.chdir(ROOT)
    return AppTest.from_file(str(ROOT / "mobile.py"), default_timeout=30).run()


def test_first_screen_recommends_a_parking_and_asks_only_about_a_car_trip(monkeypatch):
    at = _screen(monkeypatch)
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "fa-card best" in text                       # the recommended parking card
    labels = [w.label for w in [*at.selectbox, *at.number_input]]
    assert "How are you getting there?" not in labels   # own car only
    assert "People in your group" not in labels


def test_plan_button_shows_the_stub_plan_as_tiles(monkeypatch):
    at = _screen(monkeypatch)
    at.button(key="m_go").click().run()
    assert not at.exception and not at.error
    text = " ".join(m.value for m in at.markdown)
    assert "fa-grid" in text and "Leave by" in text and "fa-strip" in text
    assert any("Demo stub" in w.value for w in at.warning)


def test_second_example_has_no_parking_cards_and_still_renders(monkeypatch):
    at = _screen(monkeypatch)
    at.session_state["m_scenario"] = "stadium"
    at.run()
    assert not at.exception
    assert 'class="fa-card' not in " ".join(m.value for m in at.markdown)
