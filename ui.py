"""The look shared by app.py and mobile.py, and the address picker.

The look follows a maps app: one accent color, filled inputs, big rounded buttons, cards instead of tables.
Colors and the font live in .streamlit/config.toml; this file adds what the theme cannot express.

Addresses: ready-made ones carry coordinates read from OpenStreetMap (Nominatim) on December 12, 2026.
An address the user types is looked up in the same service; when the lookup fails the text is still used
as written, only without a pin and a distance.
"""

from __future__ import annotations

import html
import json
import math
import urllib.parse
import urllib.request

import streamlit as st

from i18n import t

# Where the trip starts. `label` is the chip, `address` goes into the field and to the agent.
ORIGINS: list[dict] = [
    {"label": "Brickell", "address": "Brickell City Centre, 701 S Miami Ave, Miami, FL", "lat": 25.767392, "lon": -80.192912},
    {"label": "Downtown", "address": "Bayfront Park, 301 Biscayne Blvd, Miami, FL", "lat": 25.776205, "lon": -80.186060},
    {"label": "Miami Beach", "address": "1111 Lincoln Rd, Miami Beach, FL", "lat": 25.790764, "lon": -80.140819},
    {"label": "Little Havana", "address": "1500 SW 8th St, Miami, FL", "lat": 25.765626, "lon": -80.219634},
    {"label": "Coconut Grove", "address": "CocoWalk, 3015 Grand Ave, Miami, FL", "lat": 25.728644, "lon": -80.242038},
    {"label": "Coral Gables", "address": "Coral Gables City Hall, 405 Biltmore Way, Coral Gables, FL", "lat": 25.749140, "lon": -80.263433},
    {"label": "MIA Airport", "address": "Miami International Airport, 2100 NW 42nd Ave, Miami, FL", "lat": 25.794979, "lon": -80.286723},
    {"label": "Doral", "address": "8300 NW 36th St, Doral, FL", "lat": 25.809717, "lon": -80.330912},
    {"label": "Aventura", "address": "Aventura Mall, 19501 Biscayne Blvd, Aventura, FL", "lat": 25.957903, "lon": -80.142238},
    {"label": "Sunny Isles", "address": "18070 Collins Ave, Sunny Isles Beach, FL", "lat": 25.942681, "lon": -80.121560},
    {"label": "Fort Lauderdale", "address": "1 E Las Olas Blvd, Fort Lauderdale, FL", "lat": 26.119566, "lon": -80.142656},
]
# Where the trip can end, besides the two full examples: a venue and its address, no event invented.
DESTINATIONS: list[dict] = [
    {"label": "Kaseya Center", "address": "Kaseya Center, 601 Biscayne Blvd, Miami, FL", "lat": 25.781360, "lon": -80.187944},
    {"label": "Convention Center", "address": "Miami Beach Convention Center, 1901 Convention Center Dr, Miami Beach, FL", "lat": 25.795526, "lon": -80.133515},
    {"label": "Arsht Center", "address": "Adrienne Arsht Center, 1300 Biscayne Blvd, Miami, FL", "lat": 25.787629, "lon": -80.190059},
    {"label": "Pérez Art Museum", "address": "Pérez Art Museum Miami, 1103 Biscayne Blvd, Miami, FL", "lat": 25.786033, "lon": -80.186339},
    {"label": "Wynwood Walls", "address": "Wynwood Walls, 2516 NW 2nd Ave, Miami, FL", "lat": 25.801051, "lon": -80.199318},
]
HARD_ROCK = (25.957903, -80.238850)      # Hard Rock Stadium, 347 Don Shula Dr (OpenStreetMap)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
SOUTH_FLORIDA = "-80.90,26.60,-79.90,25.10"     # results inside this box come first; others are still allowed
ORIGIN_COLOR = [0, 122, 255]

RU = {
    "From": "Откуда", "To": "Куда",
    "Address or neighborhood": "Адрес или район",
    "Event or address": "Событие или адрес",
    "Ready-made addresses": "Готовые адреса",
    "Ready-made venues": "Готовые площадки",
    "Found on the map": "Найдено на карте",
    "{:.1f} km to the venue in a straight line": "{:.1f} км до площадки по прямой",
    "Not found on the map. Claude will still use the address as written.":
        "На карте не найдено. Claude всё равно учтёт адрес как написано.",
    "Addresses are looked up in OpenStreetMap (Nominatim).": "Адреса ищутся в OpenStreetMap (Nominatim).",
    "Drive there:": "Маршрут на машине:",
    "Your start": "Ваш старт", "start": "старт",
}


def tr(text: str) -> str:
    """Strings of this module in the interface language."""
    return RU.get(text, t(text)) if st.session_state.get("lang") == "ru" else t(text)


def apply_style() -> None:
    """Inject the shared CSS. Call once, right after st.set_page_config."""
    dark = st.context.theme.type == "dark"
    css = _CSS.replace("CARD_BG", "#2c2c2e" if dark else "#ffffff").replace(
        "ACCENT", "#0a84ff" if dark else "#007aff")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


_CSS = """
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {display: none !important;}
header[data-testid="stHeader"] {background: transparent !important; height: 0 !important;}
[data-testid="stMainBlockContainer"] {padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1320px;}
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {display: none;}

/* buttons: tall, rounded, one accent */
[data-testid^="stBaseButton-"], [data-testid="stLinkButton"] a {min-height: 44px; border-radius: 12px !important;
  font-weight: 600 !important; transition: transform .06s ease, filter .12s ease;}
[data-testid^="stBaseButton-"]:active {transform: scale(.98);}
[data-testid^="stBaseButton-primary"] {background: ACCENT !important; border: 0 !important; color: #fff !important;
  box-shadow: 0 1px 2px rgba(0,0,0,.12);}
[data-testid^="stBaseButton-primary"]:hover {filter: brightness(1.08);}
[data-testid^="stBaseButton-secondary"], [data-testid="stLinkButton"] a {background: rgba(118,118,128,.12) !important;
  border: 0 !important; color: ACCENT !important;}
[data-testid^="stBaseButton-secondary"]:hover, [data-testid="stLinkButton"] a:hover {background: rgba(118,118,128,.2) !important;}
[data-testid^="stBaseButton-"] p {font-weight: 600; font-size: .98rem;}

/* chips: demo addresses */
button[data-variant="pills"] {min-height: 34px; border-radius: 17px !important; border: 0 !important;
  background: rgba(118,118,128,.12) !important; padding: 0 14px !important;}
button[data-variant="pills"] p {font-weight: 500; font-size: .86rem;}
button[data-variant="pills"][data-selected="true"] {background: ACCENT !important;}
button[data-variant="pills"][data-selected="true"] p {color: #fff !important; font-weight: 600;}

/* a horizontal radio becomes a segmented control */
[data-testid="stRadioGroup"] {display: inline-flex; flex-wrap: nowrap; max-width: 100%; overflow-x: auto; gap: 2px !important; padding: 3px; border-radius: 12px;
  background: rgba(118,118,128,.14); width: fit-content;}
[data-testid="stRadioOption"] {margin: 0 !important; padding: 7px 16px !important; border-radius: 9px;
  cursor: pointer; min-height: 34px; align-items: center; background: transparent;}
[data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {display: none;}
[data-testid="stRadioOption"] p {font-size: .9rem; font-weight: 500; white-space: nowrap;}
[data-testid="stRadioOption"][data-selected="true"] {background: CARD_BG; box-shadow: 0 1px 4px rgba(0,0,0,.16);}
[data-testid="stRadioOption"][data-selected="true"] p {font-weight: 600;}

/* inputs: filled, no outline until focus */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-testid="stNumberInputContainer"] {
  border-radius: 11px !important; min-height: 44px;}
[data-testid="stWidgetLabel"] p {font-size: .8rem; opacity: .65; font-weight: 500;}
[data-testid="stForm"] {border: 0 !important; padding: 0 !important;}
[data-testid="stExpander"] details {border: 0 !important; border-radius: 14px !important; background: rgba(118,118,128,.09);}
[data-testid="stExpander"] summary {min-height: 46px; font-weight: 600;}
[data-testid="stAlert"] {border-radius: 14px;}
[data-testid="stDeckGlJsonChart"], [data-testid="stDeckGlJsonChart"] > div {border-radius: 18px; overflow: hidden;}
[data-testid="stTab"] {min-height: 44px; padding: 0 6px !important; margin-right: 14px;}
[data-testid="stTab"] p {font-size: 1rem; font-weight: 600;}

/* the side panel and cards */
.st-key-panel {background: CARD_BG; border-radius: 20px; padding: 18px 18px 20px;
  box-shadow: 0 0 0 1px rgba(60,60,67,.10), 0 10px 30px rgba(0,0,0,.10);}
.fa-brand {display: flex; align-items: center; gap: 12px;}
.fa-logo {width: 40px; height: 40px; border-radius: 11px; background: ACCENT; color: #fff; display: flex;
  align-items: center; justify-content: center; font-size: 21px; box-shadow: 0 2px 8px rgba(0,122,255,.35);}
.fa-brand b {font-size: 1.45rem; font-weight: 700; letter-spacing: -.02em; line-height: 1.1; display: block;}
.fa-brand span {font-size: .88rem; opacity: .62;}
.fa-sec {font-size: .72rem; font-weight: 600; letter-spacing: .05em; text-transform: uppercase; opacity: .55;
  margin: 6px 0 -6px;}
.fa-title {font-size: 1.2rem; font-weight: 700; line-height: 1.25; letter-spacing: -.01em;}
.fa-sub {opacity: .62; font-size: .88rem; margin-top: 3px; line-height: 1.4;}
.fa-sub a, .fa-card a, .fa-found a {color: ACCENT; text-decoration: none;}
.fa-found {display: flex; gap: 10px; align-items: flex-start; font-size: .86rem; line-height: 1.4;
  background: rgba(118,118,128,.09); border-radius: 12px; padding: 10px 12px;}
.fa-found i {flex: 0 0 12px; height: 12px; margin-top: 3px; border-radius: 50%; background: ACCENT;
  box-shadow: 0 0 0 3px rgba(0,122,255,.22);}
.fa-found.miss i {background: rgba(118,118,128,.6); box-shadow: none;}
.fa-found small {display: block; opacity: .62;}
.fa-card {background: rgba(118,118,128,.10); border-radius: 16px; padding: 13px 15px; margin: 0 0 8px;}
.fa-card.best {background: rgba(52,199,89,.14); box-shadow: inset 0 0 0 1px rgba(52,199,89,.55);}
.fa-card.warn {background: rgba(255,149,0,.14); box-shadow: inset 0 0 0 1px rgba(255,149,0,.5);}
.fa-row {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 12px; align-items: baseline;}
.fa-name {font-weight: 600; font-size: 1rem; line-height: 1.3;}
.fa-price {font-weight: 700; font-size: 1.05rem; white-space: nowrap;}
.fa-meta {opacity: .72; font-size: .84rem; margin-top: 4px; line-height: 1.5;}
.fa-tag {display: inline-block; font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase;
  color: #248a3d; margin-bottom: 3px;}
.fa-bad {color: #ff3b30; font-weight: 600;}
.fa-cards {display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 8px;}
.fa-cards .fa-card {margin: 0;}
.fa-grid {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; margin: 4px 0 10px;}
.fa-tile {background: rgba(118,118,128,.10); border-radius: 16px; padding: 12px 15px;}
.fa-tile .k {opacity: .62; font-size: .8rem;}
.fa-tile .v {font-weight: 700; font-size: 1.45rem; line-height: 1.25; overflow-wrap: anywhere; letter-spacing: -.01em;}
.fa-tile.wide {grid-column: span 2;} .fa-tile.wide .v {font-size: 1.05rem; font-weight: 600;}
.fa-legend {display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: .8rem; opacity: .85;}
.st-key-lang {display: flex; align-items: flex-end;}
.fa-legend span {display: inline-flex; align-items: center; gap: 6px;}
.fa-legend a {color: ACCENT; text-decoration: none; font-weight: 500;}
.fa-dot {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px;}
"""


def brand(tagline: str) -> None:
    st.markdown(
        f'<div class="fa-brand"><div class="fa-logo">🚦</div><div><b>FlowAhead</b>'
        f'<span>{html.escape(tagline)}</span></div></div>',
        unsafe_allow_html=True,
    )


def section(title: str) -> None:
    """A small uppercase heading, like a group title in a settings list."""
    st.markdown(f'<div class="fa-sec">{html.escape(title)}</div>', unsafe_allow_html=True)


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Straight-line distance between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


@st.cache_data(ttl=3600, show_spinner=False, max_entries=200)
def geocode(query: str) -> dict | None:
    """Look an address up in OpenStreetMap. None when nothing is found or the service does not answer."""
    query = " ".join(str(query or "").split())[:200]
    if len(query) < 3:
        return None
    url = NOMINATIM_URL + "?" + urllib.parse.urlencode({
        "q": query, "format": "jsonv2", "limit": 1, "countrycodes": "us", "viewbox": SOUTH_FLORIDA,
    })
    request = urllib.request.Request(url, headers={"User-Agent": "FlowAhead-demo/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:      # noqa: S310 (fixed https host)
            found = json.loads(response.read().decode("utf-8"))
        first = found[0]
        return {"lat": float(first["lat"]), "lon": float(first["lon"]), "name": str(first.get("display_name") or query)}
    except (OSError, ValueError, LookupError, TypeError):
        return None


def locate(text: str, known: list[dict]) -> dict | None:
    """Coordinates for an address: a ready-made one from the list, otherwise a lookup."""
    text = " ".join(str(text or "").split())
    for place in known:
        if text.casefold() in (place["address"].casefold(), place["label"].casefold()):
            return {"lat": place["lat"], "lon": place["lon"], "name": place["address"]}
    return geocode(text)


def address_field(label: str, key: str, known: list[dict], default: str, chips_label: str,
                  placeholder: str = "", on_change=None) -> str:
    """A text field with chips of ready-made addresses under it. A chip fills the field; typing clears the chip."""
    chip_key = f"{key}_chip"
    by_label = {p["label"]: p["address"] for p in known}
    if key not in st.session_state:
        st.session_state[key] = by_label.get(default, default)
        st.session_state[chip_key] = default if default in by_label else None
    elif st.session_state.get(chip_key) and by_label.get(st.session_state[chip_key]) != st.session_state[key]:
        st.session_state[chip_key] = None       # the text was edited: no chip describes it any more

    def pick() -> None:
        chosen = st.session_state.get(chip_key)
        if chosen in by_label:
            st.session_state[key] = by_label[chosen]
        if on_change:
            on_change()

    value = st.text_input(label, key=key, max_chars=200, placeholder=placeholder, on_change=on_change)
    st.pills(chips_label, list(by_label), key=chip_key, on_change=pick, label_visibility="collapsed")
    return value.strip()


def found_line(text: str, spot: dict | None, venue: tuple[float, float] | None) -> None:
    """Under the field: what the map found for this address, and how far the venue is."""
    if not text:
        return
    if not spot:
        st.markdown(
            f'<div class="fa-found miss"><i></i><div>'
            f'{html.escape(tr("Not found on the map. Claude will still use the address as written."))}</div></div>',
            unsafe_allow_html=True,
        )
        return
    far = (tr("{:.1f} km to the venue in a straight line").format(distance_km((spot["lat"], spot["lon"]), venue))
           if venue else "")
    st.markdown(
        f'<div class="fa-found"><i></i><div>{html.escape(" ".join(spot["name"].split())[:110])}'
        f'<small>{html.escape(far)}</small></div></div>',
        unsafe_allow_html=True,
    )


def driving_links(origin: str, destination: str) -> dict:
    """Driving directions between two addresses as plain links: nothing is sent until the user opens one."""
    a, b = urllib.parse.quote_plus(origin), urllib.parse.quote_plus(destination)
    return {"apple": f"https://maps.apple.com/?saddr={a}&daddr={b}&dirflg=d",
            "google": f"https://www.google.com/maps/dir/?api=1&origin={a}&destination={b}&travelmode=driving"}
