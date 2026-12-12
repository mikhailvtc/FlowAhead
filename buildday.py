"""Demo scenario: today's Build Day at The DOCK in Wynwood, with the real parking places around it.

What is real: coordinates and street geometry (OpenStreetMap, wynwood_geo.json) and the rates and rules that
were read on the operators' own pages, each with its URL. What is not known: live occupancy, which nobody
publishes, so it is shown as Unknown. What is made up: the demo crowd, generated in memory and always
labelled simulated. Costs, walking times and the demand forecast are computed here and labelled as estimates.
"""

from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

from crowd import slot_of

GEO_PATH = Path(__file__).parent / "wynwood_geo.json"

EVENT_NAME = "Miami | Claude Community × Tavily Build Day"
EVENT_URL = "https://luma.com/claude-0cet"
VENUE_NAME = "The DOCK"
VENUE_ADDRESS = "400 NW 26th St, Miami, FL 33127"
EVENT_WHEN = "Saturday, December 12, 2026, 12:00 PM to 6:00 PM"
EVENT_LINE = f"{EVENT_NAME}, Saturday Dec 12 2026, 12:00 PM to 6:00 PM, {VENUE_NAME}, {VENUE_ADDRESS}"
START, END = "12:00", "18:00"
EVENING = "18:00"       # the MPA demand-based pilot rates start at 6 PM on Fridays and Saturdays

APPROACHES = [
    "From the north (NW 29th St)",
    "From the south (NW 20th St)",
    "From the east (N Miami Ave)",
    "From the west (NW 5th Ave)",
]

MPA_PILOT_URL = "https://www.miamiparking.com/wynwood-demand-based-parking-pricing-pilot-program/"
UNKNOWN = "Unknown"
PILOT_NOTE = (
    "Miami Parking Authority pilot in Wynwood since December 1, 2026: $5.00/h in high-demand zones and $1.50/h "
    "in lower-demand zones, Fridays and Saturdays from 6 PM to midnight. This event ends at 6 PM, so the pilot "
    "rate matters only if you stay later. Before 6 PM the standard rate applies; its amount is not stated on the "
    "Miami Parking Authority pages we read."
)

# One entry per parking option, checked on December 12, 2026. A number is here only when it was read on
# `source_url` and confirmed by a second, independent read; everything else is None and the screen says
# Unknown. `rate_text` says in words what the page states and what it does not.
#   tiers           posted table: (up to N hours, total price)
#   weekend_12h     posted price of 12 hours on a weekend (the event is on a Saturday)
#   evening_hourly  rate from 6 PM (the pilot), when the page names this street
#   height_ft       published clearance; `height_ft_high` when two published values disagree
_BASE = {"operator": "", "hourly": None, "daily_max": None, "flat": None, "evening_hourly": None, "tiers": None,
         "weekend_12h": None, "height_ft": None, "height_ft_high": None, "height_text": "", "capacity": None,
         "capacity_note": "", "zone": None, "source_url": ""}
PLACES: list[dict] = [
    {
        **_BASE, "id": "wynwood-garage", "kind": "garage", "label": "Wynwood Garage (321 NW 26th St)",
        "short": "Wynwood Garage", "operator": "LAZ Parking",
        "rate_text": "The operator's rate table could not be read. ParkMobile, a reseller, showed $18.00 for a "
                     "3-hour reservation with no date: a quote, not a tariff. Open 24 hours.",
        "height_ft": 6.67, "height_ft_high": 8.17,
        "height_text": "6'8\" or 8'2\": two ParkMobile pages disagree",
        "capacity": 428, "capacity_note": "2019 press release",
        "source_url": "https://app.parkmobile.io/reservation/12388",
        "more_sources": [       # the 6'8" clearance; the 428 spaces and the operator (2019)
            "https://parkmobile.io/parking/locations/fl/miami-parking/parking-lot/wynwood-garage",
            "https://www.parking.net/parking-news/laz-parking/opens-miami-parking-garage-events-management",
        ],
    },
    {
        **_BASE, "id": "545-wyn-garage", "kind": "garage", "label": "545 WYN Garage (545 NW 26th St)",
        "short": "545 WYN Garage", "operator": "Legacy Parking",
        "tiers": [(1, 3.0), (2, 6.0), (3, 9.0), (4, 12.0), (5, 15.0), (6, 18.0), (8, 21.0), (9, 24.0),
                  (10, 27.0), (24, 30.0)],     # the page has no 6-7 hour row: the next one is used
        "weekend_12h": 15.0,
        "rate_text": "Posted rates: $3 for each hour up to $18 for 5 to 6 hours, $30 for 10 to 24 hours; "
                     "12 hours on a weekend (Friday 5 PM to Sunday midnight) $15. The table has no row for 6 to 7 "
                     "hours, so the next row ($21) is used. Open 24 hours.",
        "height_text": "not on the operator's page",
        "source_url": "https://www.legacyparking.com/facilities/545-wyn/",
    },
    {
        **_BASE, "id": "lot-245-nw-27th", "kind": "lot", "label": "Parking lot (245 NW 27th St)",
        "short": "Lot, 245 NW 27th St",
        "rate_text": "No operator or price was found for this address. Check on site that the lot is open.",
    },
    {
        **_BASE, "id": "lot-318-nw-23rd", "kind": "lot", "label": "Parking lot (318 NW 23rd St)",
        "short": "Lot, 318 NW 23rd St",
        "rate_text": "Assumption: this is the on-site lot of Mana Wynwood Convention Center, whose address this is "
                     "(its guide gives no address for the lot). The guide, dated December 2024, describes a private "
                     "240-vehicle lot: $10 to $40 depending on the day, paid on entry, no in-and-out. "
                     "The price for this date is not published.",
        "source_url": "https://manacommon.com/getting-to-mana-wynwood-transportation-and-parking-guide",
    },
    {
        **_BASE, "id": "nw-26th-st", "kind": "street", "label": "Street parking: NW 26th St",
        "rate_text": "Not named on the pilot page. Whether paid street parking is allowed here and at what rate "
                     "was not confirmed: see the signs.",
        "source_url": MPA_PILOT_URL,
    },
    *[
        {
            **_BASE, "id": street_id, "kind": "street", "label": f"Street parking: {name}",
            "operator": "Miami Parking Authority", "zone": "high", "evening_hourly": 5.0,
            "rate_text": f"Pilot high-demand zone {zone}: $5.00/h on Fridays and Saturdays, 6 PM to midnight. "
                         "Before 6 PM the standard rate applies; its amount is not stated on the pages we read.",
            "source_url": MPA_PILOT_URL,
        }
        for street_id, name, zone in (
            ("nw-24th-st", "NW 24th St", 45357), ("nw-28th-st", "NW 28th St", 45371),
            ("nw-3rd-ave", "NW 3rd Ave", 45352), ("nw-2nd-ave", "NW 2nd Ave", 45351),
        )
    ],
]
LOTS = [p["label"] for p in PLACES]
BY_LABEL = {p["label"]: p for p in PLACES}

WALK_M_PER_MIN = 80         # about 4.8 km/h
WALK_USD_PER_MIN = 0.5      # ranking only: what a minute of walking is "worth"
CROWD_USD = 5.0             # ranking only: penalty for the busiest option at the arrival time
CROWD_FLOOR = 30            # ranking only: fewer declared cars than this never earn the full penalty
LOWEST_CLEARANCE_FT = min(p["height_ft"] for p in PLACES if p["height_ft"] is not None)


@lru_cache(maxsize=1)
def load_geo() -> dict:
    """Venue, parking points and street lines from OpenStreetMap. Empty if the file is missing or broken."""
    try:
        geo = json.loads(GEO_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return geo if isinstance(geo, dict) and isinstance(geo.get("venue"), dict) else {}


def point(place_id: str) -> tuple[float, float] | None:
    for f in load_geo().get("facilities", []):
        if f.get("id") == place_id and isinstance(f.get("lat"), (int, float)) and isinstance(f.get("lon"), (int, float)):
            return f["lat"], f["lon"]
    return None


def precision(place_id: str) -> str:
    """How the point was found: address, building, interpolated (a house number guessed along the street)."""
    return next((str(f.get("precision") or "") for f in load_geo().get("facilities", []) if f.get("id") == place_id), "")


def mapped_curb_parking() -> list[dict]:
    """Street sections where OpenStreetMap itself maps curb parking lanes, as {"street", "path"}."""
    found = []
    for s in load_geo().get("streets", []):
        tags = s.get("parking_tags")
        segment = tags.get("_segment") if isinstance(tags, dict) else None
        if isinstance(segment, list) and len(segment) >= 2 and all(isinstance(x, list) and len(x) == 2 for x in segment):
            found.append({"street": str(s.get("name") or ""), "path": segment})
    return found


def street_paths(street_id: str) -> list[list[list[float]]]:
    for s in load_geo().get("streets", []):
        if s.get("id") == street_id:
            return [p for p in s.get("paths", []) if isinstance(p, list) and len(p) >= 2]
    return []


def _xy(lat: float, lon: float, lat0: float) -> tuple[float, float]:
    """Metres east and north of the equator-and-meridian origin, good enough within one neighbourhood."""
    return math.radians(lon) * 6371000 * math.cos(math.radians(lat0)), math.radians(lat) * 6371000


def _grid_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance along a north-south / east-west street grid, which is what Wynwood is."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def walk(place: dict) -> dict:
    """Walking distance from the parking option to the venue door. An estimate along the street grid from
    OpenStreetMap coordinates, not a routed path. For a street: from its nearest point."""
    venue = load_geo().get("venue") or {}
    if not isinstance(venue.get("lat"), (int, float)) or not isinstance(venue.get("lon"), (int, float)):
        return {"meters": None, "minutes": None}
    lat0 = venue["lat"]
    v = _xy(venue["lat"], venue["lon"], lat0)
    best = None
    if place["kind"] == "street":
        for path in street_paths(place["id"]):
            for (lon1, lat1), (lon2, lat2) in zip(path, path[1:]):
                a, b = _xy(lat1, lon1, lat0), _xy(lat2, lon2, lat0)
                dx, dy = b[0] - a[0], b[1] - a[1]
                span = dx * dx + dy * dy
                k = 0.0 if not span else max(0.0, min(1.0, ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / span))
                d = _grid_m(v, (a[0] + k * dx, a[1] + k * dy))
                best = d if best is None else min(best, d)
    else:
        spot = point(place["id"])
        if spot:
            best = _grid_m(v, _xy(spot[0], spot[1], lat0))
    if best is None:
        return {"meters": None, "minutes": None}
    return {"meters": int(round(best, -1)), "minutes": max(1, math.ceil(best / WALK_M_PER_MIN))}


def _minutes(hhmm: str) -> int:
    t = datetime.strptime(hhmm, "%H:%M")
    return t.hour * 60 + t.minute


def visit_cost(place: dict, arrive: str, leave: str) -> dict:
    """Parking cost for the whole stay, from what the operator publishes. `usd` is None when it is not known.

    `basis` is a short English template and `args` its numbers, so the screen can translate it.
    Hourly rates are prorated; the operator may round up.
    """
    a, b = _minutes(arrive), _minutes(leave)
    if b <= a:
        return {"usd": None, "basis": "leave after you arrive", "args": ()}
    hours = (b - a) / 60
    if place.get("flat") is not None:
        return {"usd": float(place["flat"]), "basis": "flat rate", "args": ()}
    if place.get("tiers"):
        table = next((usd for upto, usd in place["tiers"] if hours <= upto), None)
        weekend = place.get("weekend_12h") if hours <= 12 else None
        if table is not None and weekend is not None and weekend < table:      # two posted prices: show both
            return {"usd": float(weekend), "usd_high": float(table), "args": (weekend, table),
                    "basis": "posted 12-hour weekend rate ${:g} or the posted hourly table ${:g}: "
                             "the page does not say which applies"}
        if table is not None:
            return {"usd": float(table), "basis": "posted hourly table", "args": ()}
        return {"usd": None, "basis": "rate not confirmed", "args": ()}
    hourly, evening = place.get("hourly"), place.get("evening_hourly")
    cut = _minutes(EVENING)
    day_min = max(0, min(b, cut) - a)
    eve_min = max(0, b - max(a, cut))
    if hourly is None:
        if evening is not None and not day_min:     # the whole stay is inside the pilot window
            return {"usd": round(eve_min / 60 * evening, 2), "basis": "${:g}/h after 6 PM", "args": (evening,)}
        if evening is not None:
            return {"usd": None, "args": (evening,),
                    "basis": "standard rate before 6 PM was not found on the pages read; ${:g}/h after 6 PM"}
        return {"usd": None, "basis": "rate not confirmed", "args": ()}
    if evening is None or not eve_min:
        usd, basis, args = hours * hourly, "${:g}/h", (hourly,)
    else:
        usd = day_min / 60 * hourly + eve_min / 60 * evening
        basis, args = "${:g}/h, ${:g}/h after 6 PM", (hourly, evening)
    if place.get("daily_max") is not None and usd > place["daily_max"]:
        usd, basis, args = float(place["daily_max"]), "daily maximum", ()
    return {"usd": round(usd, 2), "basis": basis, "args": args}


def cost_basis(cost: dict) -> str:
    return cost["basis"].format(*cost.get("args", ()))


def fits(place: dict, vehicle_ft: float) -> bool | None:
    """True / False against the published clearance, True for open-air parking, None when a garage does not
    publish it or when two published values disagree and the vehicle is between them."""
    if place["kind"] != "garage":
        return True
    low = place.get("height_ft")
    if low is None:
        return None
    high = place.get("height_ft_high") or low
    if vehicle_ft <= low:
        return True
    return False if vehicle_ft > high else None


def simulated_trips(n: int = 140) -> list[dict]:
    """A fixed, made-up crowd for the demo. Never stored, always labelled simulated: most people aim for the
    garage next door right before noon, which is the pile-up the forecast is meant to show."""
    rng = random.Random(1212)
    start, end = datetime.strptime(START, "%H:%M"), datetime.strptime(END, "%H:%M")
    lot_w = [0.34, 0.12, 0.08, 0.06, 0.16, 0.06, 0.05, 0.05, 0.08]
    approach_w = [0.35, 0.30, 0.25, 0.10]
    trips = []
    for _ in range(n):
        arrive = start + timedelta(minutes=max(-90, min(120, int(rng.gauss(-15, 30)))))
        if rng.random() < 0.2:      # some people leave early
            leave = start + timedelta(minutes=rng.randrange(120, 300))
        else:
            leave = end + timedelta(minutes=max(-45, min(90, int(rng.gauss(5, 30)))))
        leave = max(leave, arrive + timedelta(minutes=30))
        trips.append({
            "approach": rng.choices(APPROACHES, approach_w)[0],
            "lot": rng.choices(LOTS, lot_w)[0],
            "slot": slot_of(arrive.strftime("%H:%M")),
            "leave": slot_of(leave.strftime("%H:%M")),
            "party": rng.choice([1, 1, 1, 2, 2, 3]),
            "demo": True,
        })
    return trips


def present(trips: list[dict], label: str, hhmm: str) -> int:
    """Cars declared to be parked at `label` at that clock time. A trip without a departure stays to the end."""
    return sum(1 for t in trips if t["lot"] == label and t["slot"] <= hhmm < (t.get("leave") or END))


def forecast(trips: list[dict], label: str, arrive: str) -> dict:
    """Declared demand for one option: cars there when you arrive, and the peak across the day."""
    peak, peak_at = 0, ""
    for m in range(9 * 60, 21 * 60, 15):
        hhmm = f"{m // 60:02d}:{m % 60:02d}"
        n = present(trips, label, hhmm)
        if n > peak:
            peak, peak_at = n, hhmm
    mine = [t for t in trips if t["lot"] == label]
    return {
        "declared": len(mine),
        "simulated": sum(1 for t in mine if t.get("demo")),
        "at_arrival": present(trips, label, arrive),
        "peak": peak,
        "peak_at": peak_at,
    }


def options(arrive: str, leave: str, vehicle_ft: float, trips: list[dict]) -> list[dict]:
    """Every parking option with cost, walk, height check and declared demand, best first.

    Ranking is deliberately simple and shown on screen: cost of the stay + $0.50 per minute of walking
    + up to $5 for the option with the most declared cars at the arrival time. Options with a posted price
    come first; an option that does not fit the vehicle goes last, and for a vehicle taller than the lowest
    clearance published nearby a garage whose clearance is not confirmed goes after the open-air options.
    """
    rows = []
    for p in PLACES:
        rows.append({
            "place": p, "label": p["label"], "cost": visit_cost(p, arrive, leave), "walk": walk(p),
            "fits": fits(p, vehicle_ft), "forecast": forecast(trips, p["label"], arrive),
        })
    known = [r["cost"].get("usd_high") or r["cost"]["usd"] for r in rows if r["cost"]["usd"] is not None]
    dearest = max(known, default=0.0)
    busiest = max(max((r["forecast"]["at_arrival"] for r in rows), default=0), CROWD_FLOOR)
    longest = max((r["walk"]["minutes"] or 0 for r in rows), default=0)
    for r in rows:
        cost = (r["cost"].get("usd_high") or r["cost"]["usd"]) if r["cost"]["usd"] is not None else dearest
        minutes = r["walk"]["minutes"] if r["walk"]["minutes"] is not None else longest
        r["score"] = round(cost + WALK_USD_PER_MIN * minutes + CROWD_USD * r["forecast"]["at_arrival"] / busiest, 2)
    tall = vehicle_ft > LOWEST_CLEARANCE_FT     # then a garage with no confirmed clearance is not a safe bet
    rows.sort(key=lambda r: (r["fits"] is False, tall and r["fits"] is None, r["cost"]["usd"] is None, r["score"]))
    return rows


def advice(rows: list[dict], chosen: str = "") -> dict:
    """The recommended option, and alternatives if the user's own choice is the crowded or unsuitable one."""
    usable = [r for r in rows if r["fits"] is not False]
    if not usable:
        return {"best": None, "chosen": None, "alternatives": [], "why": ""}
    best = usable[0]
    mine = next((r for r in rows if r["label"] == chosen), None)
    why = ""
    if mine and mine is not best:
        busiest = max(r["forecast"]["at_arrival"] for r in rows)
        if mine["fits"] is False:
            why = "height"
        elif busiest and mine["forecast"]["at_arrival"] == busiest and not has_room(mine):
            why = "busiest"
        else:
            why = "score"
    alternatives = [r for r in usable if r is not mine][:2] if why else []
    return {"best": best, "chosen": mine, "alternatives": alternatives, "why": why}


def has_room(row: dict) -> bool:
    """True when a published capacity shows the declared peak is under half of it: not worth a warning."""
    capacity = row["place"].get("capacity")
    return bool(capacity) and row["forecast"]["peak"] < 0.5 * capacity


def money(usd: float | None, high: float | None = None) -> str:
    """A price, or a range when two posted prices could apply, or Unknown."""
    if usd is None:
        return UNKNOWN
    return f"${usd:,.2f}" if high is None or high == usd else f"${usd:,.2f}–${high:,.2f}"


def facts_for_agent(rows: list[dict], arrive: str, leave: str, vehicle_ft: float) -> str:
    """The scenario's parking facts as plain lines for Claude's request."""
    lines = [
        f"PARKING NEAR THE VENUE (from the app's own dataset; my stay is {arrive} to {leave}, vehicle height "
        f"{vehicle_ft:g} ft). Costs are computed from published rates; 'Unknown' means no rate was confirmed. "
        "Live occupancy is not published for any of them.",
    ]
    for r in rows:
        p = r["place"]
        fit = {True: "fits", False: "DOES NOT FIT the vehicle height", None: "clearance not confirmed"}[r["fits"]]
        if p["kind"] != "garage":
            fit = "open air, no posted clearance found"
        f = r["forecast"]
        declared = f"{f['at_arrival']}" + (f" ({f['simulated']} of the {f['declared']} declared for it are SIMULATED demo trips)"
                                           if f["simulated"] else "")
        walk_min = r["walk"]["minutes"]
        lines.append(
            f"- {p['label']}: cost for the stay {money(r['cost']['usd'], r['cost'].get('usd_high'))} "
            f"({cost_basis(r['cost'])}); "
            f"walk about {walk_min if walk_min is not None else '?'} min; {fit}; "
            f"declared cars there at my arrival: {declared}"
            + (f"; source {p['source_url']}" if p.get("source_url") else "")
        )
    lines.append(
        PILOT_NOTE + f" Source: {MPA_PILOT_URL}"
    )
    lines.append(
        "Verify prices and rules on the operators' pages before you rely on them, and prefer the option that "
        "is cheap for the whole stay, fits the vehicle and is not the busiest one."
    )
    return "\n".join(lines)


# --- Map extras: walking routes and room at the curb ---------------------------------------------------------
CAR_SLOT_M = 6.7        # 22 ft, the usual US parallel stall
CURB_USABLE = 0.7       # assumption: the rest goes to driveways, hydrants, corners and crossings


def route(place_id: str) -> dict | None:
    """The routed walking path from a parking option to the venue (OpenStreetMap routing, saved in the geo
    file). For a street: from its point nearest to the venue. None when the file has no route."""
    r = (load_geo().get("routes") or {}).get(place_id)
    if isinstance(r, dict) and isinstance(r.get("path"), list) and len(r["path"]) >= 2:
        return r
    return None


def street_length_m(street_id: str) -> int:
    """Length of the street lines drawn on the map, in metres."""
    total = 0.0
    for path in street_paths(street_id):
        for (lon1, lat1), (lon2, lat2) in zip(path, path[1:]):
            a, b = _xy(lat1, lon1, lat1), _xy(lat2, lon2, lat1)
            total += math.hypot(b[0] - a[0], b[1] - a[1])
    return int(round(total))


def curb_room(place: dict) -> dict | None:
    """How many cars could stand along a street: an estimate, never a count of real or free spaces.
    Length of the drawn section / 6.7 m per car, both sides, 70% of the curb usable."""
    if place.get("kind") != "street":
        return None
    meters = street_length_m(place["id"])
    if not meters:
        return None
    tags = next((s.get("parking_tags") for s in load_geo().get("streets", []) if s.get("id") == place["id"]), None)
    return {"meters": int(round(meters, -1)), "cars": int(round(meters / CAR_SLOT_M * 2 * CURB_USABLE, -1)),
            "mapped": isinstance(tags, dict)}


def street_label_point(street_id: str) -> list[float] | None:
    """Middle vertex of the longest drawn line of a street, as [lon, lat]: where a label can stand."""
    paths = street_paths(street_id)
    if not paths:
        return None
    longest = max(paths, key=len)
    return longest[len(longest) // 2]


def directions_links(place_id: str) -> dict | None:
    """Walking directions from the parking option to the venue in Google Maps and Apple Maps (plain links)."""
    r, venue = route(place_id), load_geo().get("venue") or {}
    start = (r or {}).get("from") or ([point(place_id)[1], point(place_id)[0]] if point(place_id) else None)
    if not start or not isinstance(venue.get("lat"), (int, float)):
        return None
    a, b = f"{start[1]:.6f},{start[0]:.6f}", f"{venue['lat']:.6f},{venue['lon']:.6f}"
    return {"google": f"https://www.google.com/maps/dir/?api=1&origin={a}&destination={b}&travelmode=walking",
            "apple": f"https://maps.apple.com/?saddr={a}&daddr={b}&dirflg=w"}
