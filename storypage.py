"""The demo story screen: one scenario seen by a guest, an organizer and a city coordinator.

The page is a single self-contained HTML file (story_template.html) with the real Wynwood geometry from
wynwood_geo.json injected into it. The crowd numbers in the story are simulated and the page says so.

    build_html()         the page as a string (used by story.py inside Streamlit)
    write_standalone()   writes story.html, which opens in a browser with no server
"""

from __future__ import annotations

import json
from pathlib import Path

import buildday

HERE = Path(__file__).parent
TEMPLATE = HERE / "story_template.html"
STANDALONE = HERE / "story.html"
PLACEHOLDER = "/*__GEO__*/null"
ROUTE_IDS = ("wynwood-garage", "545-wyn-garage", "lot-245-nw-27th")
STREET_IDS = ("nw-24th-st", "nw-2nd-ave", "nw-26th-st", "nw-28th-st", "nw-3rd-ave")


def _latlon(path: list) -> list[list[float]]:
    """wynwood_geo.json keeps [lon, lat] (pydeck order); the page's map wants [lat, lon]."""
    return [[p[1], p[0]] for p in path if isinstance(p, (list, tuple)) and len(p) == 2]


def _nearest_on(paths: list[list[list[float]]], target: tuple[float, float]) -> list[float] | None:
    """The point of a street's drawn lines closest to `target` ([lat, lon]): where its marker stands."""
    best, best_d = None, float("inf")
    for path in paths:
        for a, b in zip(path, path[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            k = 0.0 if not (dx or dy) else max(0.0, min(1.0, ((target[0] - a[0]) * dx + (target[1] - a[1]) * dy)
                                                         / (dx * dx + dy * dy)))
            p = [a[0] + dx * k, a[1] + dy * k]
            d = (p[0] - target[0]) ** 2 + (p[1] - target[1]) ** 2
            if d < best_d:
                best, best_d = p, d
    return best


# Street-parking markers stand on the street's own line, next to these spots (kept apart from other markers).
STREET_MARKS = {"nw-24th-st": (25.7999, -80.2046), "nw-2nd-ave": (25.8030, -80.1991)}


def story_geo() -> dict:
    """Only what the page draws: venue, parking points, street lines, walking routes."""
    geo = buildday.load_geo()
    if not geo:
        return {}
    venue = geo["venue"]
    streets = {s["id"]: {"name": s.get("name", ""), "paths": [_latlon(p) for p in s.get("paths", [])]}
               for s in geo.get("streets", []) if s.get("id") in STREET_IDS}
    routes = {rid: {"path": _latlon(r.get("path", [])), "meters": r.get("meters")}
              for rid, r in geo.get("routes", {}).items() if rid in ROUTE_IDS and isinstance(r, dict)}
    places = {f["id"]: [f["lat"], f["lon"]] for f in geo.get("facilities", [])
              if isinstance(f.get("lat"), (int, float)) and isinstance(f.get("lon"), (int, float))}
    for street_id, target in STREET_MARKS.items():
        spot = _nearest_on(streets.get(street_id, {}).get("paths", []), target)
        if spot:
            places[street_id] = spot
    return {
        "venue": {"name": venue.get("name", ""), "address": venue.get("address", ""),
                  "at": [venue["lat"], venue["lon"]]},
        "places": places,
        "streets": streets,
        "routes": routes,
        "attribution": geo.get("attribution", ""),
    }


def build_html() -> str:
    data = json.dumps(story_geo(), ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace(PLACEHOLDER, data, 1)


def write_standalone() -> Path:
    STANDALONE.write_text(build_html(), encoding="utf-8")
    return STANDALONE


if __name__ == "__main__":
    print(write_standalone())
