"""FlowAhead, phone layout: a map on top and a sheet that slides over it, like a maps app.

Same data and agent as app.py (buildday, crowd, planner); only the screen is different.
Run: uv run streamlit run mobile.py
"""

from __future__ import annotations

import html
import os
from datetime import time
from pathlib import Path

import pydeck as pdk
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")  # keys stay on the server

import buildday  # noqa: E402
import crowd  # noqa: E402
import mapview  # noqa: E402
import official  # noqa: E402
import planner  # noqa: E402
import ui  # noqa: E402
from i18n import lang, language_note, language_switch, t  # noqa: E402
from safetext import flat, link_url, md, soft  # noqa: E402

GOALS = [
    "Be in my seat by the start with the least stress",
    "Arrive early to tailgate",
    "Leave home as late as safely possible",
]
LEVEL_COLORS = {1: "#2e9e5b", 2: "#8bc34a", 3: "#f2c037", 4: "#f08c2e", 5: "#d9363e"}
LEVEL_NAMES = {1: "free", 2: "light", 3: "busy", 4: "heavy", 5: "jam"}
SEVERITY_ICONS = {"high": "🔴", "medium": "🟠", "low": "🟡"}
KIND_ICONS = {"garage": "🏢", "lot": "🅿️", "street": "🛣️"}
MAP_COLORS = {"venue": [217, 54, 62], "garage": [33, 113, 181], "lot": [123, 79, 196], "street": [0, 150, 136]}
BEST_COLOR = [46, 158, 91]

SCENARIOS = {
    "buildday": {
        "label": "Build Day · The DOCK", "title": buildday.EVENT_NAME,
        "sub": f"{buildday.VENUE_NAME} · {buildday.VENUE_ADDRESS}",
        "event": buildday.EVENT_LINE, "origin": "Brickell", "arrive": time(11, 45),
        "approaches": buildday.APPROACHES, "lots": buildday.LOTS, "demo": buildday.simulated_trips,
        "parking": True,
        "center": (25.8013, -80.2010),   # approximate, used only until wynwood_geo.json is present
    },
    "stadium": {
        "label": "Dolphins · Hard Rock", "title": "Miami Dolphins vs Chicago Bears",
        "sub": "Hard Rock Stadium · Sunday Dec 13, 1:00 PM",
        "event": "Miami Dolphins vs Chicago Bears, Sunday Dec 13 2026, 1:00 PM, Hard Rock Stadium",
        "origin": "Sunny Isles", "arrive": time(11, 30),
        "approaches": crowd.APPROACHES, "lots": crowd.LOTS, "demo": crowd.demo_trips,
        "parking": False,
        "center": (25.9580, -80.2389),   # approximate stadium centre
    },
}

# Strings that exist only on the phone screen. Everything else goes through i18n.t().
RU = {
    "Build Day · The DOCK": "Build Day · The DOCK",
    "Dolphins · Hard Rock": "Dolphins · Hard Rock",
    "Arrive": "Приезд", "Leave": "Отъезд", "At the lot by": "На парковке к",
    "Best parking for your stay": "Лучшая парковка на ваше время",
    "walk": "пешком", "min": "мин", "declared cars": "заявленных машин",
    "Trip details": "Детали поездки", "Parking options": "Варианты парковки",
    "Shared board": "Общее табло", "Timeline": "По шагам", "Risks": "Что может пойти не так",
    "Agent steps": "Шаги агента", "Sources": "Источники", "Official notices": "Официальные уведомления",
    "Share my trip on the board (anonymous)": "Добавить мою поездку на табло (анонимно)",
    "does not fit your vehicle": "не подходит по высоте", "price unknown": "цена неизвестна",
    "Approximate map position: the OpenStreetMap file is not loaded.":
        "Положение на карте приблизительное: файл OpenStreetMap не загружен.",
    "recommended": "рекомендуем", "cars": "машин",
    "Road load near the venue (estimate)": "Нагрузка на дороги у площадки (оценка)",
    "Swipe the strip sideways.": "Ленту можно листать вбок.",
    "Leave by": "Выехать до", "Arrive by": "Приехать к", "Travel time": "В пути",
}


def tt(text: str) -> str:
    return RU.get(text, t(text)) if lang() == "ru" else t(text)


def esc(value) -> str:
    return html.escape(flat(value))


st.set_page_config(page_title="FlowAhead", page_icon="🚦", layout="centered", initial_sidebar_state="collapsed")
ui.apply_style()       # the shared look; the phone-only rules below come after it and win
st.markdown(
    """
<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], footer {display: none !important;}
[data-testid="stMainBlockContainer"], .block-container {padding: 0 0 3rem !important; max-width: 480px !important;}
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {display: none;}
.st-key-map {position: sticky; top: 0; z-index: 0; gap: 0 !important;}
.st-key-map [data-testid="stElementContainer"]:has(.fa-pill) {position: absolute; inset: 0 0 auto 0; height: 0; z-index: 5;}
.st-key-map iframe, .st-key-map [data-testid="stDeckGlJsonChart"] {border-radius: 0 !important;}
.fa-pill {position: absolute; top: 12px; left: 12px; right: 12px; z-index: 5; pointer-events: none;
  background: rgba(255,255,255,.94); color: #1c1c1e; border-radius: 14px; padding: 10px 14px;
  box-shadow: 0 2px 12px rgba(0,0,0,.22); font-weight: 600; font-size: 15px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.fa-pill small {display: block; font-weight: 400; opacity: .65; font-size: 12px; overflow: hidden; text-overflow: ellipsis;}
.st-key-sheet {position: relative; z-index: 2; margin-top: -34px; padding: 8px 16px 28px;
  background: SHEET_BG;
  border-radius: 22px 22px 0 0; box-shadow: 0 -8px 24px rgba(0,0,0,.20);}
.fa-handle {width: 40px; height: 5px; border-radius: 3px; background: rgba(127,127,127,.45); margin: 2px auto 8px;}
.fa-title {font-size: 1.25rem; font-weight: 700; line-height: 1.25;}
.fa-sub {opacity: .65; font-size: .9rem; margin-top: 2px;}
.fa-card {background: rgba(127,127,127,.12); border-radius: 16px; padding: 12px 14px; margin: 8px 0;}
.fa-card.best {background: rgba(46,158,91,.16); border: 1px solid rgba(46,158,91,.55);}
.fa-row {display: flex; justify-content: space-between; gap: 10px; align-items: baseline;}
.fa-name {font-weight: 600; font-size: 1rem; line-height: 1.3;}
.fa-price {font-weight: 700; font-size: 1.05rem; white-space: nowrap;}
.fa-meta {opacity: .75; font-size: .85rem; margin-top: 4px; line-height: 1.45;}
.fa-tag {display: inline-block; font-size: .7rem; font-weight: 700; letter-spacing: .03em; text-transform: uppercase;
  color: #2e9e5b; margin-bottom: 2px;}
.fa-bad {color: #d9363e; font-weight: 600;}
.fa-card a {font-size: .8rem;}
.fa-grid {display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 8px 0;}
.fa-tile {background: rgba(127,127,127,.12); border-radius: 16px; padding: 12px 14px;}
.fa-tile .k {opacity: .65; font-size: .8rem;}
.fa-tile .v {font-weight: 700; font-size: 1.35rem; line-height: 1.25; overflow-wrap: anywhere;}
.fa-tile.wide {grid-column: 1 / -1;} .fa-tile.wide .v {font-size: 1.05rem;}
.fa-strip {display: flex; gap: 4px; overflow-x: auto; padding-bottom: 6px; -webkit-overflow-scrolling: touch;}
.fa-strip > div {flex: 0 0 62px; text-align: center; font-size: .78rem;}
.fa-strip b {display: block; color: #fff; border-radius: 10px; padding: 10px 0; margin-top: 3px;}
.fa-bar {display: flex; align-items: center; gap: 8px; margin: 6px 0; font-size: .85rem;}
.fa-bar i {display: block; height: 10px; border-radius: 5px;}
.st-key-sheet [data-testid="stElementContainer"]:has(.stButton, .stDownloadButton),
.st-key-sheet .stButton, .st-key-sheet .stDownloadButton {width: 100% !important;}
.st-key-sheet .stButton button, .st-key-sheet .stDownloadButton button {width: 100%; min-height: 50px;
  border-radius: 14px; font-weight: 600; font-size: 1rem;}
.st-key-sheet input, .st-key-sheet [data-baseweb="select"] {font-size: 16px !important;}   /* no zoom on iOS */
.st-key-times [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; gap: 10px !important;}
.st-key-times [data-testid="stColumn"] {min-width: 0 !important; flex: 1 1 0 !important; width: auto !important;}
</style>
""".replace("SHEET_BG", "#1c1c1e" if st.context.theme.type == "dark" else "#ffffff"),
    unsafe_allow_html=True,
)


def forget_plan() -> None:
    st.session_state.pop("m_run", None)


def deck(sc: dict, rows: list[dict], best_label: str, arrive: str) -> tuple[pdk.Deck, bool]:
    """Venue, parking points and street lines. Returns the deck and whether real OSM data was used."""
    geo = buildday.load_geo() if sc["parking"] else {}
    lat, lon = (geo["venue"]["lat"], geo["venue"]["lon"]) if geo else sc["center"]
    markers = [{"position": [lon, lat], "name": esc(sc["title"]), "info": esc(sc["sub"]),
                "color": MAP_COLORS["venue"], "text": sc["sub"].split(" · ")[0], "radius": 16}]
    paths, route = [], []
    for r in rows if geo else []:
        p = r["place"]
        best = r["label"] == best_label
        if best and p["kind"] != "street" and buildday.route(p["id"]):
            route = mapview.route_layers(p["id"], esc(t("Walking route to the venue")), esc(
                t("{} → {}: {} m on foot (OpenStreetMap routing)").format(
                    p.get("short") or p["label"], buildday.VENUE_NAME, buildday.route(p["id"])["meters"])))
        item = {"name": esc(t(p["label"])), "info": esc(card_meta(r, arrive, plain=True))}
        if p["kind"] == "street":
            color = BEST_COLOR if best else MAP_COLORS["street"]
            paths += [{**item, "path": path, "color": color} for path in buildday.street_paths(p["id"])]
        else:
            point = buildday.point(p["id"])
            if point:
                markers.append({**item, "position": [point[1], point[0]], "radius": 16 if best else 12,
                                "color": BEST_COLOR if best else MAP_COLORS[p["kind"]], "text": p.get("short", "")})
    return pdk.Deck(
        map_style=mapview.map_style(bool(geo) and st.session_state.get("m_satellite", True)),
        initial_view_state=pdk.ViewState(latitude=lat - 0.0012, longitude=lon, zoom=15 if sc["parking"] else 13.5),
        tooltip={"html": "<b>{name}</b><br/>{info}", "style": {"fontSize": "13px", "maxWidth": "240px"}},
        layers=[
            pdk.Layer("PathLayer", data=paths, get_path="path", get_color="color", get_width=6,
                      width_min_pixels=6, cap_rounded=True, joint_rounded=True, opacity=0.75, pickable=True),
            pdk.Layer("ScatterplotLayer", data=markers, get_position="position", get_fill_color="color",
                      get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=3, get_radius="radius",
                      radius_min_pixels=11, radius_max_pixels=22, pickable=True),
            *route,
            *([mapview.curb_label_layer(rows)] if geo else []),
            pdk.Layer("TextLayer", data=markers, get_position="position", get_text="text", get_size=12,
                      get_color=[20, 20, 20], get_pixel_offset=[0, -24], background=True,
                      get_background_color=[255, 255, 255, 220]),
        ],
    ), bool(geo)


def card_meta(r: dict, arrive: str, plain: bool = False) -> str:
    """Walk, declared demand and height for one parking option, on one or two short lines."""
    walk, f = r["walk"], r["forecast"]
    parts = [
        f"🚶 {walk['minutes']} {tt('min')} · {walk['meters']} m" if walk["minutes"] else f"🚶 {t(buildday.UNKNOWN)}",
        f"🚗 {f['at_arrival']} {tt('declared cars')} · {arrive}",
    ]
    if plain:
        return f"{buildday.money(r['cost']['usd'], r['cost'].get('usd_high'))} · " + " · ".join(parts)
    line = " &nbsp;·&nbsp; ".join(html.escape(x) for x in parts)
    if r["fits"] is False:
        line += f'<br/><span class="fa-bad">⛔ {html.escape(tt("does not fit your vehicle"))}</span>'
    return line


def parking_card(r: dict, arrive: str, best: bool = False) -> str:
    p = r["place"]
    usd = r["cost"]["usd"]
    price = buildday.money(usd, r["cost"].get("usd_high")) if usd is not None else tt("price unknown")
    tag = f'<div class="fa-tag">★ {html.escape(tt("recommended"))}</div>' if best else ""
    src = link_url(p.get("source_url"))
    link = f'<br/><a href="{html.escape(src)}" target="_blank" rel="noopener">{html.escape(t("source"))} ↗</a>' if src else ""
    return (
        f'<div class="fa-card{" best" if best else ""}">{tag}<div class="fa-row">'
        f'<div class="fa-name">{KIND_ICONS[p["kind"]]} {esc(t(p["label"]))}</div>'
        f'<div class="fa-price">{html.escape(price)}</div></div>'
        f'<div class="fa-meta">{card_meta(r, arrive)}{link}</div></div>'
    )


def render_step(step: planner.Step) -> None:
    if step.kind == "search":
        st.markdown(f"🔎 {md(step.text)}")
    elif step.kind in ("results", "read"):
        st.text(("📖 " if step.kind == "read" else "") + step.text)      # web text: plain, no markdown
    elif step.kind == "thought":
        st.markdown(f"💭 {soft(step.text)}")
    elif step.kind == "error":
        st.warning(step.text)
    else:
        st.markdown(f"{'⏱️' if step.kind == 'limit' else '✅'} {step.text}")


def render_plan(run: planner.Run) -> None:
    plan = run.plan
    if run.fake:
        st.warning(t("Demo stub is on (USE_FAKE_CLAUDE=1): placeholder data, no live calls were made."))
    tiles = [
        (tt("Leave by"), plan["leave_by"], ""), (tt("Arrive by"), plan["arrive_by"], ""),
        (tt("Travel time"), plan["travel_time_estimate"], ""), (t("Parking"), plan["parking"]["recommendation"], " wide"),
    ]
    st.markdown(
        '<div class="fa-grid">' + "".join(
            f'<div class="fa-tile{cls}"><div class="k">{html.escape(k)}</div><div class="v">{esc(v) or "n/a"}</div></div>'
            for k, v, cls in tiles
        ) + "</div>",
        unsafe_allow_html=True,
    )
    st.success(md(plan["headline"]))
    if plan["congestion_by_hour"]:
        st.markdown(f"**{tt('Road load near the venue (estimate)')}**")
        st.markdown(
            '<div class="fa-strip">' + "".join(
                f'<div>{esc(h["hour"])}<b style="background:{LEVEL_COLORS[h["level"]]}">{t(LEVEL_NAMES[h["level"]])}</b></div>'
                for h in plan["congestion_by_hour"]
            ) + "</div>",
            unsafe_allow_html=True,
        )
        estimate = t("Claude's estimate from event size, timing and the sources below. "
                     "It is not measured traffic. Hover a block to see the reasoning.")
        st.caption(tt("Swipe the strip sideways.") + " " + estimate.rsplit(". ", 1)[0] + ".")   # no hover on a phone
    st.markdown(f"**{t('Route advice')}**\n\n{md(plan['route_advice'])}")
    st.markdown(f"**{t('Parking details')}**\n\n{md(plan['parking']['details'])}")
    with st.expander(f"🕐 {tt('Timeline')} ({len(plan['timeline'])})", expanded=True):
        for item in plan["timeline"]:
            st.markdown(f"{'🚗' if item['kind'] == 'you' else '🏟️'} **{md(item['time'])}** {md(item['what'])}")
    with st.expander(f"⚠️ {tt('Risks')} ({len(plan['risks'])})"):
        for r in plan["risks"]:
            link = f" [{t('source')}]({link_url(r['source_url'])})" if r["source_url"] else ""
            st.markdown(f"{SEVERITY_ICONS[r['severity']]} **{md(r['title'])}**: {md(r['detail'])}{link}")
        for e in plan["other_events"]:
            link = f" [{t('source')}]({link_url(e['source_url'])})" if e["source_url"] else ""
            st.markdown(f"🟣 **{md(e['name'])}** ({md(e['when'])}, {md(e['where'])}): {md(e['impact'])}{link}")
    notices = plan.get("official_notices") or []
    if notices:
        with st.expander(f"🏛️ {tt('Official notices')} ({len(notices)})"):
            shown = [{**n, **{k: md(n.get(k)) for k in ("agency", "title", "when", "where", "impact")},
                      "source_url": link_url(n.get("source_url"))} for n in notices]
            for line in official.notice_lines(shown):
                st.markdown(line)
    with st.expander(f"🔗 {tt('Sources')} ({len(plan['sources'])})"):
        for i, s in enumerate(plan["sources"], 1):
            badge = t(" 🏛️ official") if official.is_official(s["url"]) else ""
            st.markdown(f"{i}. [{md(s['title'])}]({link_url(s['url'])}){badge}: {md(s['used_for'])}")
        for a in plan["assumptions"]:
            st.markdown(f"- {md(a)}")
    with st.expander(f"🤖 {tt('Agent steps')} ({len(run.steps)})"):
        for step in run.steps:
            render_step(step)
    st.download_button(t("Download plan (Markdown)"), planner.plan_to_markdown(plan),
                       file_name="flowahead-arrival-plan.md", mime="text/markdown")


fake_mode = os.getenv("USE_FAKE_CLAUDE") == "1"
missing = [k for k in ("ANTHROPIC_API_KEY", "TAVILY_API_KEY") if not os.getenv(k)]

map_box = st.container(key="map")
sheet = st.container(key="sheet")

with sheet:
    st.markdown('<div class="fa-handle"></div>', unsafe_allow_html=True)
    language_switch()       # first, so every label below is already in the chosen language
    scenario_id = st.segmented_control(
        "Example", list(SCENARIOS), format_func=lambda k: tt(SCENARIOS[k]["label"]), default="buildday",
        key="m_scenario", on_change=forget_plan, label_visibility="collapsed",
    ) or "buildday"
    sc = SCENARIOS[scenario_id]
    st.markdown(f'<div class="fa-title">{esc(sc["title"])}</div><div class="fa-sub">{esc(sc["sub"])}</div>',
                unsafe_allow_html=True)

    with st.container(key="times"):
        if sc["parking"]:
            x, y = st.columns(2)
            arrive = x.time_input(tt("Arrive"), value=sc["arrive"], step=900, key="m_arrive")
            leave = y.time_input(tt("Leave"), value=time(18, 0), step=900, key="m_leave")
        else:
            arrive, leave = st.time_input(tt("At the lot by"), value=sc["arrive"], step=900, key="m_lot_by"), None
    arrive_s = arrive.strftime("%H:%M")
    leave_s = leave.strftime("%H:%M") if leave else ""

    best_slot = st.container()          # the recommendation, filled once the details below are read
    go = st.button(t("Plan my arrival"), type="primary", key="m_go", disabled=bool(missing) and not fake_mode)
    if missing and not fake_mode:
        st.error(t("Missing in .env: {}. For an offline demo set USE_FAKE_CLAUDE=1.").format(", ".join(missing)))
    result_slot = st.container()        # agent progress and the plan appear right under the button

    with st.expander(f"⚙️ {tt('Trip details')}"):
        event = st.text_input(t("Event"), value=sc["event"], max_chars=300, key=f"m_event_{scenario_id}")
        origin = ui.address_field(ui.tr("From"), f"m_origin_{scenario_id}", ui.ORIGINS, sc["origin"],
                                  ui.tr("Ready-made addresses"), placeholder=ui.tr("Address or neighborhood"))
        goal = st.selectbox(t("What matters most?"), GOALS, format_func=t, key="m_goal")
        vehicle_ft = (
            st.number_input(t("Vehicle height, ft"), min_value=4.0, max_value=14.0, value=6.0, step=0.5, key="m_ft")
            if sc["parking"] else 6.0
        )
        approach = st.selectbox(t("Approach to the venue"), [crowd.UNDECIDED, *sc["approaches"]], format_func=t,
                                key=f"m_approach_{scenario_id}")
        lot = st.selectbox(t("Parking"),[crowd.UNDECIDED, *sc["lots"]], format_func=t,
                           key=f"m_lot_{scenario_id}")
        share = st.checkbox(tt("Share my trip on the board (anonymous)"), value=False, key="m_share")
        demo_on = st.toggle(t("Include simulated demo trips"), value=True, key="m_demo")

    same_event = crowd.event_key(event) == crowd.event_key(sc["event"])
    if go and share and approach != crowd.UNDECIDED and lot != crowd.UNDECIDED:
        try:
            crowd.add_trip(event, approach, lot, arrive_s, 1, leave=leave_s,     # one declared trip is one car
                           approaches=sc["approaches"], lots=sc["lots"])
        except ValueError as exc:
            st.warning(t(str(exc)))
    trips = crowd.real_trips(event) + (sc["demo"]() if demo_on and same_event else [])
    board = crowd.counts(trips, sc["approaches"], sc["lots"])

    rows, best_label, parking_facts = [], "", ""
    if sc["parking"]:
        if leave <= arrive:
            st.warning(t("The departure time must be later than the arrival time."))
        rows = buildday.options(arrive_s, leave_s, float(vehicle_ft), trips)
        best = buildday.advice(rows, lot)["best"]
        best_label = best["label"] if best else ""
        parking_facts = buildday.facts_for_agent(rows, arrive_s, leave_s, float(vehicle_ft))
        with best_slot:
            if best:
                st.markdown(parking_card(best, arrive_s, best=True), unsafe_allow_html=True)
            else:
                st.warning(t("No option fits this vehicle height."))

    with result_slot:
        if go:
            forget_plan()
            mine = (
                f"MY DECLARED PLAN: approach {approach}; parking {lot}; arriving at the lot around {arrive_s}."
                if approach != crowd.UNDECIDED and lot != crowd.UNDECIDED
                else "I HAVE NOT CHOSEN AN APPROACH OR PARKING YET: recommend them."
            )
            context = "\n".join(x for x in (mine, crowd.summary_for_agent(board), parking_facts) if x)
            failure = ""
            with st.status(t("Claude is researching live sources…"), expanded=True) as status:
                try:
                    st.session_state["m_run"] = planner.plan_arrival(
                        event=event, origin=origin, goal=goal + language_note(),
                        on_step=render_step, crowd=context,
                    )
                    status.update(state="complete", expanded=False)
                except planner.PlannerError as exc:
                    status.update(label=t("Could not build the plan"), state="error", expanded=False)
                    failure = str(exc)
            if failure:
                st.error(failure)
        if st.session_state.get("m_run"):
            render_plan(st.session_state["m_run"])

    if rows:
        st.markdown(f"#### {tt('Parking options')}")
        st.markdown("".join(parking_card(r, arrive_s, best=r["label"] == best_label) for r in rows),
                    unsafe_allow_html=True)
        st.caption(t("Lot capacity is not published, so the board shows declared cars, not free spaces."))

    with st.expander(f"👥 {tt('Shared board')} · {board['cars']} {tt('cars')}"):
        if not board["cars"]:
            st.info(t("Nobody has declared a trip to this event yet. Be the first: choose an approach and parking above."))
        else:
            top = max(board["by_lot"].values()) or 1
            st.markdown("".join(
                f'<div class="fa-bar"><div style="flex:0 0 48%">{esc(t(name))}</div><div style="flex:1">'
                f'<i style="width:{max(4, 100 * n / top):.0f}%;background:{LEVEL_COLORS[min(5, 1 + int(4 * n / top))]}"></i>'
                f'</div><div style="flex:0 0 32px;text-align:right">{n}</div></div>'
                for name, n in sorted(board["by_lot"].items(), key=lambda kv: -kv[1])
            ), unsafe_allow_html=True)
            st.caption(f"{board['cars']} {tt('cars')}. "
                       + t("Lot capacity is not published, so the board shows declared cars, not free spaces."))

with map_box:
    st.markdown(f'<div class="fa-pill">🚦 FlowAhead<small>{esc(sc["sub"])}</small></div>', unsafe_allow_html=True)
    chart, real_geo = deck(sc, rows, best_label, arrive_s)
    st.pydeck_chart(chart, height=330)
    if sc["parking"] and not real_geo:
        with sheet:
            st.caption(tt("Approximate map position: the OpenStreetMap file is not loaded."))
