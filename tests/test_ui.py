"""Address picker and the "Another address" example: no network, the lookup is replaced or must not be called."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _no_network(*args, **kwargs):
    raise OSError("no network in tests")


def test_ready_made_address_needs_no_lookup(monkeypatch):
    import ui

    monkeypatch.setattr(ui, "geocode", _no_network)
    spot = ui.locate("  brickell ", ui.ORIGINS)                      # the chip's name
    assert spot and abs(spot["lat"] - 25.767) < 0.01
    spot = ui.locate("Kaseya Center, 601 Biscayne Blvd, Miami, FL", ui.DESTINATIONS)     # the full address
    assert spot and abs(spot["lon"] + 80.188) < 0.01


def test_lookup_failure_is_not_an_error(monkeypatch):
    import urllib.request

    import ui

    monkeypatch.setattr(urllib.request, "urlopen", _no_network)
    assert ui.geocode("an address nobody typed before 12345") is None
    assert ui.geocode("ab") is None                                 # too short to look up


def test_distance_and_links():
    import ui

    km = ui.distance_km((25.767392, -80.192912), (25.8011432, -80.2022558))      # Brickell → The DOCK
    assert 3.5 < km < 4.5
    links = ui.driving_links("1 Main St, Miami", "The DOCK, 400 NW 26th St")
    assert links["apple"].startswith("https://maps.apple.com/?saddr=1+Main+St%2C+Miami&daddr=")
    assert "travelmode=driving" in links["google"]


def test_another_address_plans_for_a_typed_destination(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    import crowd
    import ui

    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    monkeypatch.setattr(crowd, "DB_PATH", tmp_path / "crowd.db")
    monkeypatch.setattr(ui, "geocode", lambda query: None)          # the map finds nothing: the text still works
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.radio(key="scenario").set_value("custom").run()
    assert not at.exception
    assert at.text_input(key="event_custom").value == ""
    assert "Brickell" in at.text_input(key="origin_custom").value   # a ready-made start is already filled in

    at.button[0].click().run()                                      # no destination yet
    assert not at.exception
    assert any("first" in w.value for w in at.warning)
    assert "Your timeline" not in " ".join(m.value for m in at.markdown)

    at.text_input(key="event_custom").set_value("Jazz night, 123 Example St, Miami").run()
    at.text_input(key="origin_custom").set_value("My own street 5, Hialeah").run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception
    assert "Your timeline" in " ".join(m.value for m in at.markdown)
