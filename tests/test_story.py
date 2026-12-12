"""The demo story page: built from the real geometry, self-contained, and the Streamlit wrapper runs."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import storypage  # noqa: E402


def _geo_in_page(html: str) -> dict:
    line = next(ln for ln in html.splitlines() if ln.startswith("const GEO = "))
    return json.loads(line[len("const GEO = "):].rstrip(";").replace("<\\/", "</"))


def test_page_carries_the_real_geometry_in_lat_lon_order():
    html = storypage.build_html()
    assert storypage.PLACEHOLDER not in html
    geo = _geo_in_page(html)
    lat, lon = geo["venue"]["at"]
    assert 25 < lat < 26 and -81 < lon < -80                      # Miami, [lat, lon]
    for route_id in storypage.ROUTE_IDS:                          # every animated walking route exists
        path = geo["routes"][route_id]["path"]
        assert len(path) >= 2 and all(25 < p[0] < 26 for p in path)
    for street_id in storypage.STREET_MARKS:                      # street markers stand on their street
        assert street_id in geo["places"] and geo["streets"][street_id]["paths"]


def test_every_place_of_the_story_has_a_point_on_the_map():
    html = storypage.build_html()
    geo = _geo_in_page(html)
    ids = set(re.findall(r'\{ id: "([a-z0-9-]+)"', html))
    assert ids and ids <= set(geo["places"])


def test_both_languages_are_complete_and_simulation_is_labelled():
    html = storypage.build_html()
    block = html[html.index("const T = {"):html.index("let lang")]
    text = r'"(?:[^"\\]|\\.)*"'
    pairs = re.findall(rf"\w+: \[\s*({text}),\s*({text})\s*\]", block)
    assert len(pairs) > 60
    assert len(pairs) == len(re.findall(r"\w+: \[", block))       # every key has an English and a Russian text
    assert all(json.loads(en).strip() and json.loads(ru).strip() for en, ru in pairs)
    assert "simulated" in block.lower() and "DEMO" in block


def test_standalone_file_matches_the_template():
    assert storypage.STANDALONE.read_text(encoding="utf-8") == storypage.build_html()


def test_streamlit_wrapper_runs(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "story.py"), default_timeout=30).run()
    assert not at.exception
