"""FlowAhead: an arrival plan for a big event, researched live by Claude + Tavily.

Run: uv run streamlit run app.py
"""

from __future__ import annotations

import html
import math
import os
from datetime import date, time
from pathlib import Path

import pydeck as pdk
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")  # keys stay on the server

import buildday  # noqa: E402
import crowd  # noqa: E402
import mapview  # noqa: E402
import official  # noqa: E402
import planner  # noqa: E402  (after load_dotenv so CLAUDE_MODEL is picked up)
import ui  # noqa: E402
from i18n import language_note, language_switch, t  # noqa: E402
from safetext import flat, link_url, md, soft  # noqa: E402

DEFAULT_EVENT = "Miami Dolphins vs Chicago Bears, Sunday Dec 13 2026, 1:00 PM, Hard Rock Stadium"
GOALS = [
    "Be in my seat by the start with the least stress",
    "Arrive early to tailgate",
    "Leave home as late as safely possible",
]
LEVEL_COLORS = {1: "#2e9e5b", 2: "#8bc34a", 3: "#f2c037", 4: "#f08c2e", 5: "#d9363e"}
LEVEL_NAMES = {1: "free", 2: "light", 3: "busy", 4: "heavy", 5: "jam"}
SEVERITY_ICONS = {"high": "🔴", "medium": "🟠", "low": "🟡"}
OPTION_A, OPTION_B = planner.OPTION_NAMES
STUB_WARNING = "Demo stub is on (USE_FAKE_CLAUDE=1): placeholder data, no live calls were made."

GENERIC_GOALS = ["Be there by the start with the least stress", "Arrive early", "Leave home as late as safely possible"]
GENERIC_APPROACHES = ["From the north", "From the south", "From the east", "From the west"]
GENERIC_LOTS = ["Venue parking", "Garage nearby", "Street parking", "Drop-off / rideshare"]
_GEO_VENUE = buildday.load_geo().get("venue") or {}

# Ready-made examples. Each one brings its own event, approaches and parking options; the rest of the
# screen (form, shared board, agent, plan) is the same for all of them. "custom" is any other address.
SCENARIOS = {
    "buildday": {
        "label": "Build Day · The DOCK",
        "title": buildday.EVENT_NAME, "sub": f"{buildday.VENUE_NAME} · {buildday.VENUE_ADDRESS}",
        "url": buildday.EVENT_URL, "pin": buildday.VENUE_NAME,
        "venue": (_GEO_VENUE.get("lat", 25.8011432), _GEO_VENUE.get("lon", -80.2022558)),
        "address": f"{buildday.VENUE_NAME}, {buildday.VENUE_ADDRESS}",
        "event": buildday.EVENT_LINE, "origin": "Brickell", "arrive": time(11, 45),
        "approaches": buildday.APPROACHES, "lots": buildday.LOTS, "demo": buildday.simulated_trips,
        "parking_map": True, "goals": GENERIC_GOALS,
    },
    "stadium": {
        "label": "Dolphins · Hard Rock",
        "title": "Miami Dolphins vs Chicago Bears", "sub": "Hard Rock Stadium · Sunday Dec 13, 1:00 PM",
        "pin": "Hard Rock Stadium", "venue": ui.HARD_ROCK,
        "address": "Hard Rock Stadium, 347 Don Shula Dr, Miami Gardens, FL",
        "event": DEFAULT_EVENT, "origin": "Sunny Isles", "arrive": time(11, 30),
        "approaches": crowd.APPROACHES, "lots": crowd.LOTS, "demo": crowd.demo_trips,
        "parking_map": False, "goals": GOALS,
    },
    "custom": {
        "label": "Another address",
        "title": "Another address", "sub": "Type an event or an address, or pick a venue below.",
        "pin": "", "venue": None, "address": "",
        "event": "", "origin": "Brickell", "arrive": time(18, 0),
        "approaches": GENERIC_APPROACHES, "lots": GENERIC_LOTS, "demo": list,
        "parking_map": False, "goals": GENERIC_GOALS,
    },
}
MAP_COLORS = {"venue": [217, 54, 62], "garage": [33, 113, 181], "lot": [123, 79, 196], "street": [0, 150, 136]}
ZONE_COLORS = {"high": [240, 140, 46], "low": [46, 158, 91]}     # MPA pilot zones, when the page names them
CURB_COLOR = [20, 110, 60]      # a section where OpenStreetMap maps curb parking lanes
FIT_TEXT = {True: "fits", False: "does not fit", None: "Unknown"}

st.set_page_config(page_title="FlowAhead", page_icon="🚦", layout="wide")
ui.apply_style()


def render_step(step: planner.Step) -> None:
    if step.kind == "search":
        st.markdown(f"🔎 **{t('Search:')}** {md(step.text)}")
    elif step.kind == "results":
        st.text(step.text)          # titles come from the web: plain text, no markdown
    elif step.kind == "read":
        st.markdown(f"📖 **{t('Reading the page to confirm:')}**")
        st.text(step.text)
    elif step.kind == "thought":
        st.markdown(f"💭 {soft(step.text)}")
    elif step.kind == "error":
        st.warning(step.text)
    elif step.kind == "limit":
        st.markdown(f"⏱️ {step.text}")
    else:
        st.markdown(f"✅ {step.text}")


def congestion_strip(hours: list[dict]) -> str:
    cells = []
    for h in hours:
        color = LEVEL_COLORS[h["level"]]
        cells.append(
            f'<div title="{html.escape(flat(h["why"]))}" style="flex:1;min-width:54px;text-align:center">'
            f'<div style="font-size:0.8rem;opacity:0.75">{html.escape(flat(h["hour"]))}</div>'
            f'<div style="background:{color};color:#fff;border-radius:6px;padding:10px 0;font-weight:600">'
            f'{t(LEVEL_NAMES[h["level"]])}</div></div>'
        )
    return f'<div style="display:flex;gap:4px;flex-wrap:wrap">{"".join(cells)}</div>'


def big_number(label: str, value: str, size: str = "1.7rem") -> str:
    """A metric that wraps instead of truncating long values."""
    return (
        f'<div style="font-size:0.85rem;opacity:0.7">{html.escape(label)}</div>'
        f'<div style="font-size:{size};font-weight:600;line-height:1.3;margin-bottom:0.8rem">'
        f'{html.escape(flat(value) or t("n/a"))}</div>'
    )


def option_note(trip: dict) -> str:
    """What defines one option: the goal and the user's own note. The trip is always by the user's own car."""
    return " · ".join(x for x in (t(trip.get("goal", "")), trip.get("note")) if x)


def render_comparison(run_a: planner.Run, run_b: planner.Run, trip_a: dict, trip_b: dict) -> str:
    """Two options of one trip side by side. Returns the "Compared options" section for the export."""
    a, b = run_a.plan, run_b.plan
    st.markdown(f"#### {t('Compare two options')}")
    if run_a.fake or run_b.fake:
        st.warning(t(STUB_WARNING))
    st.caption(f"{t(OPTION_A)}: {md(option_note(trip_a))}  \n{t(OPTION_B)}: {md(option_note(trip_b))}")
    table = [f"| | {t(OPTION_A)} | {t(OPTION_B)} |", "|---|---|---|"]
    for r in planner.compare_rows(a, b):
        table.append(f"| **{t(r['label'])}**{' 🔁' if r['changed'] else ''} | {md(r['a'])} | {md(r['b'])} |")
    st.markdown("\n".join(table))
    st.caption(t("🔁 differs between the options. Times are estimates, as in the plan below."))

    reasons = planner.parking_reasons(a, b)
    if reasons:
        st.markdown(f"**{t('Why the parking recommendation changes')}**")
        for name, r in zip(planner.OPTION_NAMES, reasons):
            link = f" [{t('source')}]({link_url(r['source_url'])})" if r["source_url"] else ""
            st.markdown(f"- **{t(name)}: {md(r['recommendation'])}.** {md(r['reason'])}{link}")

    preferred = st.radio(
        t("Which option do you prefer?"), planner.OPTION_NAMES, format_func=t, horizontal=True, key="preferred"
    )
    st.caption(t(planner.BOOKING_NOTE))
    notes = tuple(" · ".join(x for x in (tr.get("goal"), tr.get("note")) if x) for tr in (trip_a, trip_b))
    return planner.comparison_markdown(a, b, notes, preferred)      # the export stays in English


def render_plan(run: planner.Run, comparison: str = "") -> None:
    plan = run.plan
    ev = plan["event"]
    if run.fake:
        st.warning(t(STUB_WARNING))

    st.subheader(md(ev["name"]) or t("Your event"))
    st.caption(" · ".join(md(x) for x in (ev["venue"], ev["date"], t("starts {}").format(ev['start_time'])) if x))
    att = plan.get("attendance") or {}
    st.markdown(f"👥 **{t('Expected crowd:')}** {planner.attendance_line(att)}")
    if att.get("note"):
        st.text(att["note"])        # may quote the web: plain text, no markdown
    if att.get("source_url"):
        st.markdown(f"[{t('Attendance source')}]({link_url(att['source_url'])})")
    st.success(md(plan["headline"]))

    notices = plan.get("official_notices") or []
    if notices:
        st.markdown(f"#### 🏛️ {t('Official notices')}")
        shown = [
            {**n, **{k: md(n.get(k)) for k in ("agency", "title", "when", "where", "impact")},
             "source_url": link_url(n.get("source_url"))}
            for n in notices
        ]
        for line in official.notice_lines(shown):
            st.markdown(line)
        note = t(
            "Government pages only. Motorcade routes are never published: only announced restrictions are shown."
        )
        if any(n.get("checked_at") for n in notices):   # only when the app really fetched the page
            note += " " + t("Last checked: when FlowAhead last retrieved the page through Tavily.")
        st.caption(note)

    tiles = [
        (t("Leave by"), plan["leave_by"], ""), (t("Arrive by"), plan["arrive_by"], ""),
        (t("Travel time (estimate)"), plan["travel_time_estimate"], ""),
        (t("Parking"), plan["parking"]["recommendation"], " wide"),
    ]
    st.markdown(
        '<div class="fa-grid">' + "".join(
            f'<div class="fa-tile{cls}"><div class="k">{html.escape(k)}</div>'
            f'<div class="v">{html.escape(flat(v) or t("n/a"))}</div></div>' for k, v, cls in tiles
        ) + "</div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    left.markdown(f"**{t('Parking details')}**\n\n{md(plan['parking']['details'])}")
    right.markdown(f"**{t('Route advice')}**\n\n{md(plan['route_advice'])}")

    if plan["congestion_by_hour"]:
        st.markdown(f"#### {t('Expected road load near the venue')}")
        st.markdown(congestion_strip(plan["congestion_by_hour"]), unsafe_allow_html=True)
        st.caption(t(
            "Claude's estimate from event size, timing and the sources below. "
            "It is not measured traffic. Hover a block to see the reasoning."
        ))
        with st.expander(t("Why these levels")):
            for h in plan["congestion_by_hour"]:
                st.markdown(f"- **{md(h['hour'])}** ({t(LEVEL_NAMES[h['level']])}): {md(h['why'])}")

    left, right = st.columns(2)
    with left:
        st.markdown(f"#### {t('Your timeline')}")
        for item in plan["timeline"]:
            icon = "🚗" if item["kind"] == "you" else "🏟️"
            st.markdown(f"{icon} **{md(item['time'])}** {md(item['what'])}")
        st.caption(t("🚗 your steps · 🏟️ official schedule"))
    with right:
        st.markdown(f"#### {t('What could go wrong')}")
        if not plan["risks"]:
            st.write(t("No specific risks found."))
        for r in plan["risks"]:
            link = f" [{t('source')}]({link_url(r['source_url'])})" if r["source_url"] else ""
            st.markdown(f"{SEVERITY_ICONS[r['severity']]} **{md(r['title'])}**: {md(r['detail'])}{link}")
        if plan["other_events"]:
            st.markdown(f"#### {t('Also happening that day')}")
            for e in plan["other_events"]:
                link = f" [{t('source')}]({link_url(e['source_url'])})" if e["source_url"] else ""
                crowd = t(", about {:,} people").format(e['expected_people']) if e.get("expected_people") else ""
                st.markdown(
                    f"🟣 **{md(e['name'])}** ({md(e['when'])}, {md(e['where'])}{crowd}): {md(e['impact'])}{link}"
                )

    if plan["assumptions"]:
        with st.expander(t("Assumptions and what could not be confirmed")):
            for a in plan["assumptions"]:
                st.markdown(f"- {md(a)}")

    st.markdown(f"#### {t('Sources')}")
    if not plan["sources"]:
        st.write(t("No sources."))
    for i, s in enumerate(plan["sources"], 1):
        badge = t(" 🏛️ official") if official.is_official(s["url"]) else ""
        st.markdown(f"{i}. [{md(s['title'])}]({link_url(s['url'])}){badge}: {md(s['used_for'])}")

    st.download_button(
        t("Download plan (Markdown)"),
        planner.plan_to_markdown(plan, comparison),
        file_name="flowahead-arrival-plan.md",
        mime="text/markdown",
    )
    if not run.fake:
        st.caption(t("{} · {} web lookups · {:.0f}s").format(run.model, run.tool_calls, run.seconds))


def heat_color(n: int, top: int) -> str:
    """Same five colors as the road-load strip, relative to the busiest cell on the board."""
    if not n:
        return "transparent"
    return LEVEL_COLORS[min(5, 1 + int(4 * n / max(top, 1)))]


def render_board(event: str, sc: dict) -> dict:
    """The shared board: what FlowAhead users declared for this event. Returns the counts."""
    demo_on = bool(sc["event"]) and crowd.event_key(event) == crowd.event_key(sc["event"]) and st.toggle(
        t("Include simulated demo trips"), value=True, key="demo_on"
    )
    trips = crowd.real_trips(event) + (sc["demo"]() if demo_on else [])
    c = crowd.counts(trips, sc["approaches"], sc["lots"])
    if not c["cars"]:
        st.info(t("Nobody has declared a trip to this event yet. Be the first: choose an approach and parking above."))
        return c
    real = c["cars"] - c["demo"]
    st.caption(
        t("{} cars. Declared by users: {}, simulated demo: {}. Drivers who did not declare are not counted, "
          "so real roads carry more. Hover a cell for the number.").format(c["cars"], real, c["demo"])
    )
    top = max([n for row in c["by_slot"].values() for n in row.values()] or [1])
    head = "".join(
        f'<th style="font-weight:500;font-size:0.75rem;opacity:0.75;padding:2px 3px">{html.escape(s)}</th>'
        for s in c["slots"]
    )
    rows = []
    for a in sc["approaches"]:
        cells = "".join(
            f'<td title="{n}" style="background:{heat_color(n, top)};color:#fff;text-align:center;'
            f'font-size:0.75rem;border-radius:4px;padding:6px 2px;min-width:30px">{n or ""}</td>'
            for n in (c["by_slot"][a].get(s, 0) for s in c["slots"])
        )
        rows.append(f'<tr><td style="padding-right:8px;font-size:0.85rem;white-space:nowrap">'
                    f'{html.escape(t(a))}</td>{cells}</tr>')
    st.markdown(f'**{t("Approaches: cars arriving per 15 minutes")}**', unsafe_allow_html=False)
    st.markdown(
        f'<div style="overflow-x:auto"><table style="border-collapse:separate;border-spacing:2px">'
        f'<tr><th></th>{head}</tr>{"".join(rows)}</table></div>',
        unsafe_allow_html=True,
    )
    st.markdown(f'**{t("Parking: cars declared")}**')
    lot_top = max(c["by_lot"].values()) or 1
    bars = []
    for lot, n in sorted(c["by_lot"].items(), key=lambda kv: -kv[1]):
        bars.append(
            f'<div style="display:flex;align-items:center;gap:8px;margin:2px 0">'
            f'<div style="width:46%;font-size:0.85rem">{html.escape(t(lot))}</div>'
            f'<div style="flex:1"><div style="width:{100 * n / lot_top:.0f}%;background:{heat_color(n, lot_top)};'
            f'height:18px;border-radius:4px"></div></div><div style="width:40px;text-align:right">{n}</div></div>'
        )
    st.markdown("".join(bars), unsafe_allow_html=True)
    if not sc["parking_map"]:
        st.caption(t("Lot capacity is not published, so the board shows declared cars, not free spaces."))
    return c


def cost_note(cost: dict) -> str:
    """Where the cost comes from, in the interface language."""
    return t(cost["basis"]).format(*cost["args"])


def price(cost: dict) -> str:
    """The cost of the stay: a number, a range when two posted prices could apply, or Unknown."""
    return t(buildday.money(cost["usd"], cost.get("usd_high")))


def demand_text(r: dict, arrive: str) -> str:
    """Declared cars at the arrival time and at the peak, against the capacity when one is published."""
    p, f = r["place"], r["forecast"]
    if not f["declared"]:
        return t("no declared trips yet")
    text = t("declared cars at {1}: {0}; peak {2} at {3}").format(f["at_arrival"], arrive, f["peak"], f["peak_at"])
    if p.get("capacity") and f["peak"]:
        text += ". " + t("The peak is {:.0f}% of {} spaces ({})").format(
            100 * f["peak"] / p["capacity"], p["capacity"], t(p["capacity_note"]))
    return text


def row_facts(r: dict, arrive: str) -> list[str]:
    """One parking option in words: cost, walk, height, declared demand, live occupancy."""
    p = r["place"]
    walk = r["walk"]
    height = t(FIT_TEXT[r["fits"]]) if p["kind"] == "garage" else t("open air; no posted clearance was found, check the sign")
    if p["kind"] == "garage" and p.get("height_text"):
        height += f" ({t('clearance')}: {t(p['height_text'])})"
    return [
        f"{t('Cost for your stay')}: {price(r['cost'])} ({cost_note(r['cost'])})",
        f"{t('Walk to the venue')}: "
        + (t("about {} min ({} m)").format(walk["minutes"], walk["meters"]) if walk["minutes"] else t(buildday.UNKNOWN)),
        f"{t('Vehicle height')}: {height}",
        f"{t('Declared demand (forecast)')}: {demand_text(r, arrive)}"
        + (". " + t("{} of {} declared are simulated").format(r["forecast"]["simulated"], r["forecast"]["declared"])
           if r["forecast"]["simulated"] else ""),
        f"{t('Occupancy now')}: {t(buildday.UNKNOWN)}",
        *curb_facts(p),
        *([t("Position: interpolated along the street, OpenStreetMap has no mapped address here")]
          if buildday.precision(p["id"]) == "interpolated" else []),
    ]


def curb_facts(p: dict) -> list[str]:
    """Parking type and room at the curb for a street: what OpenStreetMap maps, and an estimate."""
    room = buildday.curb_room(p)
    if not room:
        return []
    kind = (t("parallel, both sides (OpenStreetMap, one section)") if room["mapped"]
            else t("not mapped in OpenStreetMap, check the signs"))
    return [
        f"{t('Parking type')}: {kind}",
        t("Room at the curb (estimate): about {} cars along {} m, if parallel parking on both sides").format(
            room["cars"], room["meters"]),
    ]


def esc(value) -> str:
    return html.escape(flat(value))


def pin_text(text: str) -> str:
    """A label next to a pin. The map's text layer draws only ASCII, so other text gets no label."""
    text = flat(text)[:40]
    return text if text.isascii() else ""


def origin_marker(origin: dict | None) -> list[dict]:
    """The blue dot where the trip starts, when the address was found on the map."""
    if not origin:
        return []
    return [{"position": [origin["lon"], origin["lat"]], "name": html.escape(ui.tr("Your start")),
             "info": html.escape(flat(origin["name"])[:120]), "color": ui.ORIGIN_COLOR, "text": "Start"}]


def parking_deck(rows: list[dict], arrive: str, satellite: bool = False, focus: dict | None = None,
                 origin: dict | None = None) -> pdk.Deck:
    """Garages and open lots as separate markers, street parking as colored lines, the venue in red."""
    geo = buildday.load_geo()
    venue = geo["venue"]
    markers = [{
        "position": [venue["lon"], venue["lat"]], "name": html.escape(f"{buildday.VENUE_NAME}: {t('the event')}"),
        "info": html.escape(buildday.VENUE_ADDRESS), "color": MAP_COLORS["venue"], "text": buildday.VENUE_NAME,
    }, *origin_marker(origin)]
    paths = []
    for r in rows:
        p = r["place"]
        item = {"name": html.escape(p["label"]), "info": "<br/>".join(html.escape(x) for x in row_facts(r, arrive))}
        if p["kind"] == "street":
            color = ZONE_COLORS.get(p.get("zone"), MAP_COLORS["street"])
            paths += [{**item, "path": path, "color": color} for path in buildday.street_paths(p["id"])]
        else:
            point = buildday.point(p["id"])
            if point:
                markers.append({**item, "position": [point[1], point[0]], "color": MAP_COLORS[p["kind"]],
                                "text": p["short"]})
    curbs = [
        {"path": c["path"], "color": CURB_COLOR,
         "name": html.escape(f"{c['street']}: {t('curb parking lanes mapped in OpenStreetMap')}"),
         "info": html.escape(t("Parallel parking on both sides of this section, as mapped in OpenStreetMap"))}
        for c in buildday.mapped_curb_parking()
    ]
    return pdk.Deck(
        map_style=mapview.map_style(satellite),     # default basemap or satellite imagery: neither needs a token
        initial_view_state=pdk.ViewState(latitude=venue["lat"], longitude=venue["lon"], zoom=15.3),
        tooltip={"html": "<b>{name}</b><br/>{info}", "style": {"fontSize": "12px"}},
        layers=[
            pdk.Layer("PathLayer", data=curbs, get_path="path", get_color="color", get_width=12,
                      width_min_pixels=12, cap_rounded=True, pickable=True),      # an outline under the street line
            pdk.Layer("PathLayer", data=paths, get_path="path", get_color="color", get_width=5,
                      width_min_pixels=5, cap_rounded=True, joint_rounded=True, opacity=0.75, pickable=True),
            pdk.Layer("ScatterplotLayer", data=markers, get_position="position", get_fill_color="color",
                      get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=2, get_radius=14,
                      radius_min_pixels=9, radius_max_pixels=20, pickable=True),
            *(mapview.route_layers(
                focus["place"]["id"], html.escape(t("Walking route to the venue")),
                html.escape(t("{} → {}: {} m on foot (OpenStreetMap routing)").format(
                    focus["place"].get("short") or focus["label"], buildday.VENUE_NAME,
                    buildday.route(focus["place"]["id"])["meters"])),
            ) if focus and focus["place"]["kind"] != "street" and buildday.route(focus["place"]["id"]) else []),
            mapview.curb_label_layer(rows),
            pdk.Layer("TextLayer", data=markers, get_position="position", get_text="text", get_size=12,
                      get_color=[20, 20, 20], get_pixel_offset=[0, -20], background=True,
                      get_background_color=[255, 255, 255, 215]),
        ],
    )


def simple_deck(venue: tuple[float, float] | None, origin: dict | None, title: str) -> pdk.Deck:
    """A plain map for a venue without parking data: the venue, the start, both in view."""
    markers = origin_marker(origin)
    if venue:
        markers.insert(0, {"position": [venue[1], venue[0]], "name": esc(title), "info": "",
                           "color": MAP_COLORS["venue"], "text": pin_text(title)})
    if venue and origin:
        km = ui.distance_km(venue, (origin["lat"], origin["lon"]))
        lat, lon = (venue[0] + origin["lat"]) / 2, (venue[1] + origin["lon"]) / 2
        zoom = max(8.5, min(14.0, 14.4 - math.log2(max(km, 0.5))))
    elif venue:
        lat, lon, zoom = venue[0], venue[1], 13.5
    elif origin:
        lat, lon, zoom = origin["lat"], origin["lon"], 12.0
    else:
        lat, lon, zoom = 25.7743, -80.1937, 10.5        # Miami
    return pdk.Deck(
        map_style=None,
        initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom),
        tooltip={"html": "<b>{name}</b><br/>{info}", "style": {"fontSize": "12px"}},
        layers=[
            pdk.Layer("ScatterplotLayer", data=markers, get_position="position", get_fill_color="color",
                      get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=3, get_radius=14,
                      radius_min_pixels=10, radius_max_pixels=20, pickable=True),
            pdk.Layer("TextLayer", data=[m for m in markers if m["text"]], get_position="position",
                      get_text="text", get_size=12, get_color=[20, 20, 20], get_pixel_offset=[0, -22],
                      background=True, get_background_color=[255, 255, 255, 220]),
        ],
    )


def legend_dot(color: list[int], label: str, line: bool = False) -> str:
    shape = "width:22px;height:5px;border-radius:3px" if line else "width:11px;height:11px;border-radius:50%"
    return (f'<span><i style="display:inline-block;{shape};background:rgb({color[0]},{color[1]},{color[2]})"></i>'
            f'{html.escape(label)}</span>')


def walk_text(r: dict) -> str:
    walk = r["walk"]
    return t("about {} min ({} m)").format(walk["minutes"], walk["meters"]) if walk["minutes"] else t("walk: Unknown")


def parking_card(r: dict, arrive: str, tag: str = "") -> str:
    """One parking option as a card: name, cost of the stay, walk, declared cars, what the price is based on."""
    p = r["place"]
    color = ZONE_COLORS.get(p.get("zone"), MAP_COLORS[p["kind"]]) if p["kind"] == "street" else MAP_COLORS[p["kind"]]
    meta = " · ".join(esc(x) for x in (
        walk_text(r), t("declared cars at {1}: {0}").format(r["forecast"]["at_arrival"], arrive)))
    meta += f"<br/>{esc(cost_note(r['cost']))}"
    if r["fits"] is False:
        meta += f'<br/><span class="fa-bad">{esc(t(FIT_TEXT[False]))}</span>'
    elif r["fits"] is None:
        meta += f"<br/>⚠️ {esc(t('Clearance height is not confirmed: check the sign before you enter.'))}"
    src = link_url(p.get("source_url"))
    if src:
        meta += f'<br/><a href="{html.escape(src)}" target="_blank" rel="noopener">{esc(t("source"))} ↗</a>'
    head = f'<div class="fa-tag">★ {esc(tag)}</div>' if tag else ""
    return (
        f'<div class="fa-card{" best" if tag else ""}">{head}<div class="fa-row">'
        f'<div class="fa-name"><i class="fa-dot" style="background:rgb({color[0]},{color[1]},{color[2]})"></i>'
        f'{esc(t(p["label"]))}</div><div class="fa-price">{esc(price(r["cost"]))}</div></div>'
        f'<div class="fa-meta">{meta}</div></div>'
    )


def parking_stage(rows: list[dict], trips: list[dict], arrive: str, leave: str, vehicle_ft: float, chosen: str,
                  origin: dict | None) -> None:
    """Next to the form: the map, then the recommended parking for this stay."""
    adv = buildday.advice(rows, chosen)
    focus = adv["chosen"] or adv["best"]
    if buildday.load_geo():
        satellite = st.session_state.get("satellite_view", True)
        st.pydeck_chart(parking_deck(rows, arrive, satellite, focus, origin), height=470)
        zones = {r["place"].get("zone") for r in rows if r["place"]["kind"] == "street"}
        street_legend = (       # only the kinds that are really on the map
            (legend_dot(ZONE_COLORS["high"], t("street parking, high-demand zone after 6 PM"), line=True)
             if "high" in zones else "")
            + (legend_dot(ZONE_COLORS["low"], t("street parking, low-demand zone"), line=True)
               if "low" in zones else "")
            + (legend_dot(MAP_COLORS["street"], t("street parking"), line=True)
               if zones - set(ZONE_COLORS) else "")
        )
        route = ""
        links = buildday.directions_links(focus["place"]["id"]) if focus else None
        if links and focus["place"]["kind"] != "street" and buildday.route(focus["place"]["id"]):
            route = (
                legend_dot(mapview.ROUTE_COLOR, t("walking route") + f": {focus['place']['short']} → "
                           f"{buildday.VENUE_NAME}, {buildday.route(focus['place']['id'])['meters']} m", line=True)
                + f'<span><a href="{links["apple"]}" target="_blank" rel="noopener">{t("Open in Apple Maps")} ↗</a></span>'
                + f'<span><a href="{links["google"]}" target="_blank" rel="noopener">{t("Open in Google Maps")} ↗</a></span>'
            )
        st.toggle(t("Satellite view"), value=True, key="satellite_view")
        st.markdown(
            '<div class="fa-legend">' + legend_dot(MAP_COLORS["venue"], t("the event"))
            + legend_dot(MAP_COLORS["garage"], t("garage")) + legend_dot(MAP_COLORS["lot"], t("open lot"))
            + street_legend
            + (legend_dot(CURB_COLOR, t("curb parking lanes mapped in OpenStreetMap"), line=True)
               if buildday.mapped_curb_parking() else "")
            + (legend_dot(ui.ORIGIN_COLOR, ui.tr("Your start")) if origin else "") + route + "</div>",
            unsafe_allow_html=True,
        )
        st.caption(
            t("Numbers like \"~240 cars\" are an estimate of room at the curb, not free spaces. "
              "© OpenStreetMap contributors.") + (" " + mapview.SATELLITE_CREDIT + "." if satellite else ""))
    else:
        st.info(t("Map data (wynwood_geo.json) is missing, so only the table is shown."))

    best = adv["best"]
    if leave <= arrive:
        st.warning(t("The departure time must be later than the arrival time."))
        best = None         # no stay to recommend for
    elif best:
        st.markdown(parking_card(best, arrive, tag=f"{t('Recommended for your stay')} · {arrive} → {leave}"),
                    unsafe_allow_html=True)
    else:
        st.warning(t("No option fits this vehicle height."))
    mine = adv["chosen"]
    if best and mine and adv["why"]:
        reason = {
            "height": t("Your choice does not fit a {:g} ft vehicle.").format(vehicle_ft),
            "busiest": t("Your choice is the most requested one at {}: {} declared cars.").format(
                arrive, mine["forecast"]["at_arrival"])
            + (" " + t("{} of {} declared are simulated").format(
                mine["forecast"]["simulated"], mine["forecast"]["declared"]) + "."
               if mine["forecast"]["simulated"] else ""),
            "score": t("Another option ranks higher for this stay: a posted price, a shorter walk or fewer declared cars."),
        }[adv["why"]]
        st.warning(f"**{md(t(mine['label']))}**: {reason}")
        st.markdown(f"**{t('Alternatives')}**")
        st.markdown('<div class="fa-cards">' + "".join(parking_card(r, arrive) for r in adv["alternatives"])
                    + "</div>", unsafe_allow_html=True)
    real = sum(1 for x in trips if not x.get("demo"))
    st.caption(t(
        "Forecast from declared trips: {} by users, {} simulated. It is intent, not a count of free spaces. "
        "Live occupancy was not found for these places, so it is shown as Unknown."
    ).format(real, len(trips) - real))


def parking_list(rows: list[dict], arrive: str) -> None:
    """Every parking option as a card, best first; the full table is one tap away."""
    st.markdown('<div class="fa-cards">' + "".join(
        parking_card(r, arrive, tag=t("recommended") if i == 0 and r["fits"] is not False else "")
        for i, r in enumerate(rows)) + "</div>", unsafe_allow_html=True)
    table = [
        f"| {t('Parking')} | {t('Cost for your stay')} | {t('Walk to the venue')} | {t('Vehicle height')} | "
        f"{t('Declared demand (forecast)')} | {t('Occupancy now')} |",
        "|---|---|---|---|---|---|",
    ]
    small = '<span style="font-size:0.78rem;opacity:0.75">{}</span>'
    for r in rows:
        p, f, walk = r["place"], r["forecast"], r["walk"]
        link = "".join(
            f" [{t('source')}{' ' + str(n) if n > 1 else ''}]({link_url(u)})"
            for n, u in enumerate([p.get("source_url"), *p.get("more_sources", [])], 1) if u
        )
        published = "<br/>" + small.format(md(t(p["rate_text"]))) if p.get("rate_text") else ""
        cost = f"**{md(price(r['cost']))}**<br/>{small.format(md(cost_note(r['cost'])))}"
        if p["kind"] == "garage":
            height = t(FIT_TEXT[r["fits"]]) + (
                "<br/>" + small.format(md(t(p["height_text"]))) if p.get("height_text") else "")
        else:
            height = t("open air")
        demand = md(demand_text(r, arrive))
        if f["simulated"]:
            demand += "<br/>" + small.format(t("{} of {} declared are simulated").format(f["simulated"], f["declared"]))
        table.append(
            f"| **{md(t(p['label']))}**{link}{published} | {cost} | "
            + (t("about {} min ({} m)").format(walk["minutes"], walk["meters"]) if walk["minutes"] else t(buildday.UNKNOWN))
            + f" | {height} | {demand} | {t(buildday.UNKNOWN)} |"
        )
    with st.expander(t("Full table: published rates, clearance, sources")):
        st.markdown("\n".join(table), unsafe_allow_html=True)
    st.caption(t(
        "Best first: options with a posted price, then the rest. Within each group the order is the cost of "
        "the stay + $0.50 per minute of walking + up to $5 for the most requested option at your arrival time; "
        "an option that does not fit the vehicle goes last. Cost comes from the published rate, the operator "
        "may round up. Walking is an estimate along the street grid, not a routed path."
    ).replace("$", "\\$"))
    st.info(f"🏛️ {md(t(buildday.PILOT_NOTE))} [{t('source')}]({link_url(buildday.MPA_PILOT_URL)})")


def about_data() -> None:
    """What is real on this screen and what is not, and where the map comes from."""
    for line in (
        "**Real:** coordinates and street geometry from OpenStreetMap; rates and rules read on the operators' "
        "pages and the Miami Parking Authority site; for Wynwood Garage, whose operator page could not be "
        "read, figures from the reseller ParkMobile and a 2019 press release. A source link is shown where "
        "one exists.",
        "**Unknown:** live occupancy. It was not found on any page we could read, so the app never shows a "
        "number of free spaces. A price that is not posted is Unknown too.",
        "**Forecast:** declared demand, the sum of trips that app users announced in advance.",
        "**Simulated:** the demo trips. They are generated in memory, never stored, and can be switched off "
        "on the shared board below.",
        "**Estimate:** road load by hour comes from Claude in the plan below; there is no live traffic feed. "
        "Google Maps Places and Routes are not connected in this build, so walking times are grid estimates.",
        "**Live:** press Plan my arrival and Claude researches today's rates, restrictions and local news "
        "with Tavily, with sources.",
    ):
        st.markdown(f"- {t(line)}")
    st.caption(t("Labels like \"~240 cars\" are an estimate of room at the curb (length of the drawn section, "
                 "6.7 m per car, both sides, 70% usable), not a count of real or free spaces."))
    curbs = buildday.mapped_curb_parking()
    if curbs:
        st.caption(t(
            "Real geometry: © OpenStreetMap contributors. Lines mark the streets named for street parking. "
            "OpenStreetMap maps curb parking lanes only on this section: {}. For the other sections it does "
            "not say where parking is allowed, so check the signs. Hover for details."
        ).format(", ".join(c["street"] for c in curbs)))
    else:
        st.caption(t(
            "Real geometry: © OpenStreetMap contributors. Lines mark the streets named for street parking; "
            "OpenStreetMap does not say which curb sections allow it, so check the signs. Hover for details."
        ))
    st.caption(ui.tr("Addresses are looked up in OpenStreetMap (Nominatim)."))


def crowd_context(approach: str, lot: str, arrive: str, c: dict) -> str:
    """What the agent hears about the shared board: the user's own intent, then everyone's declared load."""
    mine = (
        f"MY DECLARED PLAN: approach {approach}; parking {lot}; arriving at the lot around {arrive}."
        if approach != crowd.UNDECIDED and lot != crowd.UNDECIDED
        else "I HAVE NOT CHOSEN AN APPROACH OR PARKING YET: recommend them."
    )
    return mine + "\n" + crowd.summary_for_agent(c)


def forget_plan() -> None:
    """Another example is another trip: drop the plan that was built for the previous one."""
    for key in ("run", "run_b", "trip_a", "trip_b", "preferred"):
        st.session_state.pop(key, None)


# --- The screen -------------------------------------------------------------------------------------------
head, lang_box = st.columns([3, 1], vertical_alignment="center")
with lang_box.container(key="lang", horizontal_alignment="right"):
    language_switch()       # first, so every label below is already in the chosen language
with head:
    ui.brand(t("An arrival plan for a big event: Claude checks schedules, parking and closures with Tavily."))

fake_mode = os.getenv("USE_FAKE_CLAUDE") == "1"
missing = [k for k in ("ANTHROPIC_API_KEY", "TAVILY_API_KEY") if not os.getenv(k)]
if missing and not fake_mode:
    st.error(t("Missing in .env: {}. For an offline demo set USE_FAKE_CLAUDE=1.").format(", ".join(missing)))
    st.stop()

scenario_id = st.radio(
    t("Ready-made examples"), list(SCENARIOS), format_func=lambda k: t(SCENARIOS[k]["label"]),
    horizontal=True, key="scenario", on_change=forget_plan, label_visibility="collapsed",
)
sc = SCENARIOS[scenario_id]
custom = scenario_id == "custom"

side, stage = st.columns([5, 8], gap="medium")
with side:
    panel = st.container(key="panel")

stay_leave = None
vehicle_ft = 6.0
with panel:
    link = f' · <a href="{html.escape(sc["url"])}" target="_blank" rel="noopener">{esc(t("event page"))} ↗</a>' if sc.get("url") else ""
    st.markdown(f'<div class="fa-title">{esc(t(sc["title"]))}</div>'
                f'<div class="fa-sub">{esc(t(sc["sub"]))}{link}</div>', unsafe_allow_html=True)
    if custom:
        event = ui.address_field(
            ui.tr("To"), "event_custom", ui.DESTINATIONS, "", ui.tr("Ready-made venues"),
            placeholder=ui.tr("Event or address"), on_change=forget_plan)
        place = ui.locate(event, ui.DESTINATIONS) if event else None
        venue = (place["lat"], place["lon"]) if place else None
        destination = event
    else:
        event = st.text_input(ui.tr("To"), value=sc["event"], max_chars=300, key=f"event_{scenario_id}")
        venue, destination = sc["venue"], sc["address"]
    origin = ui.address_field(
        ui.tr("From"), f"origin_{scenario_id}", ui.ORIGINS, sc["origin"], ui.tr("Ready-made addresses"),
        placeholder=ui.tr("Address or neighborhood"))
    start = ui.locate(origin, ui.ORIGINS) if origin else None
    ui.found_line(origin, start, venue)
    if origin and destination:
        links = ui.driving_links(origin, destination)
        st.caption(ui.tr("Drive there:"))
        g, h = st.columns(2)
        g.link_button("Apple Maps", links["apple"], width="stretch")
        h.link_button("Google Maps", links["google"], width="stretch")

    if sc["parking_map"]:
        x, y, z = st.columns(3)
        arrive = x.time_input(t("Arrive"), value=sc["arrive"], step=900, key="stay_arrive")
        stay_leave = y.time_input(t("Leave"), value=time(18, 0), step=900, key="stay_leave")
        vehicle_ft = z.number_input(
            t("Height, ft"), min_value=4.0, max_value=14.0, value=6.0, step=0.5, key="vehicle_ft",
            help=t("Vehicle height, ft"),
        )
    else:
        arrive = st.time_input(t("At the lot by"), value=sc["arrive"], step=900, key=f"arrive_{scenario_id}")
    leave = stay_leave

    with st.form("trip", border=False):
        goals = sc["goals"]
        goal_labels = [t(g) for g in goals]     # the trip is always by the user's own car: no travel mode to choose
        approach_opts = [crowd.UNDECIDED, *sc["approaches"]]
        lot_opts = [crowd.UNDECIDED, *sc["lots"]]
        with st.expander(t("Trip settings: goal, approach, parking")):
            goal = goals[goal_labels.index(st.selectbox(t("What matters most?"), goal_labels, key=f"goal_{scenario_id}"))]
            approach = approach_opts[[t(x) for x in approach_opts].index(
                st.selectbox(t("Approach to the venue"), [t(x) for x in approach_opts], key=f"approach_{scenario_id}"))]
            lot = lot_opts[[t(x) for x in lot_opts].index(
                st.selectbox(t("Parking or drop-off"), [t(x) for x in lot_opts], key=f"lot_{scenario_id}"))]
            share = st.checkbox(t("Add my trip to the shared board (anonymous: approach, parking, time)"), value=True)
            st.caption(t("Declare your approach and parking, and other drivers see the load in advance."))
        go = st.form_submit_button(t("Plan my arrival"), type="primary", width="stretch")
        declare_only = st.form_submit_button(t("Only declare my trip"), width="stretch")

    if (go or declare_only) and not event:
        st.warning(t("Type the event or the address first."))
        go = declare_only = False
    if (go or declare_only) and share:
        if approach == crowd.UNDECIDED or lot == crowd.UNDECIDED:
            st.info(t("Trip not added to the board: choose an approach and a parking option first."))
        elif st.session_state.get("declared") == (event, approach, lot, f"{arrive:%H:%M}", f"{leave:%H:%M}" if leave else ""):
            st.info(t("This trip is already on the shared board."))      # a second click must not count twice
        else:
            try:
                crowd.add_trip(
                    event, approach, lot, arrive.strftime("%H:%M"), 1,       # one declared trip is one car
                    leave=leave.strftime("%H:%M") if leave else "", approaches=sc["approaches"], lots=sc["lots"],
                )
            except ValueError as exc:
                st.warning(t(str(exc)))
            else:
                st.session_state["declared"] = (event, approach, lot, f"{arrive:%H:%M}", f"{leave:%H:%M}" if leave else "")
                st.success(t("Your trip is on the shared board. Thank you: the next drivers will see it."))

arrive_s = arrive.strftime("%H:%M")
same_event = bool(sc["event"]) and crowd.event_key(event) == crowd.event_key(sc["event"])
parking_facts, parking_rows = "", []
with stage:
    if sc["parking_map"]:
        leave_s = leave.strftime("%H:%M")
        stay_trips = crowd.real_trips(event) + (sc["demo"]() if same_event and st.session_state.get("demo_on", True) else [])
        parking_rows = buildday.options(arrive_s, leave_s, float(vehicle_ft), stay_trips)
        parking_stage(parking_rows, stay_trips, arrive_s, leave_s, float(vehicle_ft), lot, start)
        if same_event and leave_s > arrive_s:     # only for this very event
            parking_facts = buildday.facts_for_agent(parking_rows, arrive_s, leave_s, float(vehicle_ft))
    else:
        st.pydeck_chart(simple_deck(venue, start, destination.split(",")[0] if custom else sc["pin"]), height=470)
        legend = legend_dot(MAP_COLORS["venue"], t("the event")) if venue else ""
        legend += legend_dot(ui.ORIGIN_COLOR, ui.tr("Your start")) if start else ""
        st.markdown(f'<div class="fa-legend">{legend}</div>', unsafe_allow_html=True)
        if custom and event and not venue:
            st.caption(ui.tr("Not found on the map. Claude will still use the address as written."))
        st.caption("© OpenStreetMap contributors. " + ui.tr("Addresses are looked up in OpenStreetMap (Nominatim)."))

plan_box = st.container()       # the agent's progress and the plan, right under the map

if sc["parking_map"]:
    tab_parking, tab_board, tab_about = st.tabs([t("Parking options"), t("Shared board"), t("About the data")])
    with tab_parking:
        parking_list(parking_rows, arrive_s)
    with tab_about:
        about_data()
else:
    (tab_board,) = st.tabs([t("Shared board")])
with tab_board:
    board = render_board(event, sc)


def research(trip: dict, key: str, label: str) -> None:
    """Run the agent for one option and keep the result in the session under `key`."""
    failure = ""
    inputs = {k: trip[k] for k in ("event", "origin", "goal", "change", "crowd") if k in trip}
    inputs["goal"] += language_note()
    with st.status(label, expanded=True) as status:
        try:
            result = planner.plan_arrival(**inputs, on_step=render_step)
        except planner.PlannerError as exc:
            status.update(label=t("Could not build the plan"), state="error", expanded=False)
            failure = str(exc)
        else:
            st.session_state[key] = result
            st.rerun()
    if failure:
        st.error(failure)   # outside the status box so it stays visible


with plan_box:
    if go:
        forget_plan()
        st.session_state["trip_a"] = {
            # a venue alone names no date: say which day is meant
            "event": event + (f" (the visit is today, {date.today():%A, %B %d, %Y}, arriving by {arrive_s})" if custom else ""),
            "origin": origin, "goal": goal,
            "crowd": "\n".join(x for x in (crowd_context(approach, lot, arrive_s, board), parking_facts) if x),
        }
        research(st.session_state["trip_a"], "run", t("Claude is researching live sources…"))

    run = st.session_state.get("run")
    trip = st.session_state.get("trip_a")     # "trip" itself is the form's key
    if run:
        if trip:    # a second option for the same trip is optional: one plan works as before
            with st.expander(t("Compare with a second option for the same trip")):
                with st.form("option_b", border=False):
                    st.caption(t("Same event and starting point. Change what matters most, or describe another change."))
                    goal_b = goals[goal_labels.index(st.selectbox(
                        t("What matters most?"), goal_labels, index=(goals.index(trip["goal"]) + 1) % len(goals) if trip["goal"] in goals else 0, key="goal_b"
                    ))]
                    note_b = st.text_input(
                        t("Anything else to change? (optional)"), max_chars=160, key="note_b",
                        placeholder=t("Arrive 15 minutes earlier  ·  Another lot, a longer walk is fine"),
                    )
                    go_b = st.form_submit_button(t("Build Option B"))
            if go_b:
                note_b = note_b.strip()
                if goal_b == trip["goal"] and not note_b:
                    st.warning(t("Change at least one thing to get a second option."))
                else:
                    st.session_state.pop("run_b", None)
                    st.session_state.pop("preferred", None)
                    st.session_state["trip_b"] = {
                        **trip, "goal": goal_b, "note": note_b,
                        "change": note_b or "the goal as given above",
                    }
                    research(st.session_state["trip_b"], "run_b", t("Claude is researching Option B…"))

        run_b, trip_b = st.session_state.get("run_b"), st.session_state.get("trip_b")
        shown, comparison = run, ""
        if run_b and trip and trip_b:
            comparison = render_comparison(run, run_b, trip, trip_b)
            if st.session_state.get("preferred") == OPTION_B:
                shown = run_b
            st.markdown(f"#### {t('Full plan:')} {t(OPTION_B if shown is run_b else OPTION_A)}")
        with st.expander(t("How the agent got here ({} steps)").format(len(shown.steps))):
            for step in shown.steps:
                render_step(step)
        render_plan(shown, comparison)
