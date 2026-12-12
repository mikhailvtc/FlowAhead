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

    next(b for b in at.button if b.label == "Build Option B").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Compare two options" in text and "Why the parking recommendation changes" in text
    assert "Leave by" in text and "Full plan: Option A" in text
    assert any("does not reserve parking" in c.value for c in at.caption)
    assert any("Demo stub" in w.value for w in at.warning)

    at.radio(key="preferred").set_value("Option B").run()
    assert not at.exception
    assert "Full plan: Option B" in " ".join(m.value for m in at.markdown)


def test_declaring_a_trip_puts_it_on_the_board(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    import crowd

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.setattr(crowd, "DB_PATH", tmp_path / "crowd.db")
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.selectbox(key="approach_buildday").select_index(1)
    at.selectbox(key="lot_buildday").select_index(1)
    next(b for b in at.button if b.label == "Only declare my trip").click().run()   # no agent run
    assert not at.exception
    assert len(crowd.real_trips(at.text_input[0].value)) == 1
    assert any("shared board" in s.value for s in at.success)


def test_build_day_example_opens_with_parking_options(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    import crowd

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.setattr(crowd, "DB_PATH", tmp_path / "crowd.db")
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    assert "Build Day" in at.text_input[0].value                # the example is there as soon as the app opens
    text = " ".join(m.value for m in at.markdown)
    assert "Recommended for your stay" in text and "Wynwood Garage" in text and "Street parking: NW 26th St" in text
    assert "Unknown" in text                                        # live occupancy is never invented
    assert any("simulated" in c.value for c in at.caption)

    at.selectbox(key="approach_buildday").select_index(1)
    at.selectbox(key="lot_buildday").select_index(1)
    next(b for b in at.button if b.label == "Only declare my trip").click().run()
    assert not at.exception
    trips = crowd.real_trips(at.text_input[0].value)
    assert len(trips) == 1 and trips[0]["leave"] == "18:00"       # arrival and departure are both declared


def test_stadium_example_is_one_click_away(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.radio(key="scenario").set_value("stadium").run()
    assert not at.exception
    assert "Hard Rock Stadium" in at.text_input[0].value
    assert "Recommended for your stay" not in " ".join(m.value for m in at.markdown)
    assert any("Orange lots" in o for o in at.selectbox(key="lot_stadium").options)
