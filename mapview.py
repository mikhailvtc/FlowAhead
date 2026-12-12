"""Map pieces shared by app.py and mobile.py: satellite imagery, the walking route, room-at-the-curb labels.

Satellite tiles are Esri World Imagery, loaded by the browser with no key. The route is a real routed
walking path saved in wynwood_geo.json; the curb numbers are an estimate and are labelled as one.
"""

from __future__ import annotations

import base64
import json

import pydeck as pdk

import buildday

SATELLITE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
SATELLITE_CREDIT = "Imagery © Esri, Maxar, Earthstar Geographics"
ROUTE_COLOR = [66, 133, 244]


def map_style(satellite: bool) -> str | None:
    """None is Streamlit's default street basemap. For satellite: a one-layer raster style, passed inline as
    a data: URL so no token and no extra file is needed."""
    if not satellite:
        return None
    style = {
        "version": 8,
        "sources": {"sat": {"type": "raster", "tiles": [SATELLITE_URL], "tileSize": 256, "maxzoom": 19,
                            "attribution": SATELLITE_CREDIT}},
        "layers": [{"id": "sat", "type": "raster", "source": "sat"}],
    }
    return "data:application/json;base64," + base64.b64encode(json.dumps(style).encode()).decode()


def route_layers(place_id: str, name: str, info: str) -> list[pdk.Layer]:
    """A blue line with a white outline from the parking option to the venue; nothing if there is no route."""
    r = buildday.route(place_id)
    if not r:
        return []
    data = [{"path": r["path"], "name": name, "info": info}]
    return [
        pdk.Layer("PathLayer", id="route-outline", data=data, get_path="path", get_color=[255, 255, 255],
                  get_width=9, width_min_pixels=9, cap_rounded=True, joint_rounded=True),
        pdk.Layer("PathLayer", id="route", data=data, get_path="path", get_color=ROUTE_COLOR, get_width=5,
                  width_min_pixels=5, cap_rounded=True, joint_rounded=True, pickable=True),
    ]


def curb_label_layer(rows: list[dict]) -> pdk.Layer:
    """'~N cars' at the middle of every street-parking line (the estimate from buildday.curb_room)."""
    data = []
    for r in rows:
        room, spot = buildday.curb_room(r["place"]), buildday.street_label_point(r["place"]["id"])
        if room and spot:
            data.append({"position": spot, "text": f"~{room['cars']} cars"})
    return pdk.Layer("TextLayer", id="curb-labels", data=data, get_position="position", get_text="text",
                     get_size=11, get_color=[20, 20, 20], background=True,
                     get_background_color=[255, 255, 255, 225])
