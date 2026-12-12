"""FlowAhead: an arrival plan for a big event, researched live by Claude + Tavily.

Run: uv run streamlit run app.py
"""

from __future__ import annotations

import html
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")  # keys stay on the server

import official  # noqa: E402
import planner  # noqa: E402  (after load_dotenv so CLAUDE_MODEL is picked up)
from i18n import language_note, language_switch, t  # noqa: E402
from safetext import flat, link_url, md, soft  # noqa: E402

DEFAULT_EVENT = "Miami Dolphins vs Chicago Bears, Sunday Dec 13 2026, 1:00 PM, Hard Rock Stadium"
MODES = ["Car (I need parking)", "Rideshare (Uber / Lyft)", "Public transit or shuttle"]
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

st.set_page_config(page_title="FlowAhead", page_icon="🚦", layout="wide")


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
    """What defines one option: travel mode, goal and the user's own note."""
    return " · ".join(x for x in (t(trip.get("mode", "")), t(trip.get("goal", "")), trip.get("note")) if x)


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
    notes = tuple(" · ".join(x for x in (tr.get("mode"), tr.get("goal"), tr.get("note")) if x) for tr in (trip_a, trip_b))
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

    c1, c2, c3, c4 = st.columns([1, 1, 1, 2])
    c1.markdown(big_number(t("Leave by"), plan["leave_by"]), unsafe_allow_html=True)
    c2.markdown(big_number(t("Arrive by"), plan["arrive_by"]), unsafe_allow_html=True)
    c3.markdown(big_number(t("Travel time (estimate)"), plan["travel_time_estimate"]), unsafe_allow_html=True)
    c4.markdown(big_number(t("Park / drop-off"), plan["parking"]["recommendation"], size="1.1rem"), unsafe_allow_html=True)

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


language_switch()
st.title("🚦 FlowAhead")
st.caption(t(
    "Know the jam before it happens. Tell us where you are going: Claude researches the live web with Tavily "
    "(official schedules, parking, closures, other events that day) and builds your arrival plan with sources."
))

fake_mode = os.getenv("USE_FAKE_CLAUDE") == "1"
missing = [k for k in ("ANTHROPIC_API_KEY", "TAVILY_API_KEY") if not os.getenv(k)]
if missing and not fake_mode:
    st.error(t("Missing in .env: {}. For an offline demo set USE_FAKE_CLAUDE=1.").format(", ".join(missing)))
    st.stop()

with st.form("trip"):
    a, b = st.columns([3, 2])
    event = a.text_input(t("Event"), value=DEFAULT_EVENT, max_chars=300)
    origin = b.text_input(t("Starting from (a neighborhood is enough)"), value="Sunny Isles Beach", max_chars=120)
    c, d, e = st.columns([2, 1, 2])
    mode_labels = [t(m) for m in MODES]
    mode = MODES[mode_labels.index(c.selectbox(t("How are you getting there?"), mode_labels))]
    party = d.number_input(t("People in your group"), min_value=1, max_value=12, value=2)
    goal_labels = [t(g) for g in GOALS]
    goal = GOALS[goal_labels.index(e.selectbox(t("What matters most?"), goal_labels))]
    go = st.form_submit_button(t("Plan my arrival"), type="primary")

def research(trip: dict, key: str, label: str) -> None:
    """Run the agent for one option and keep the result in the session under `key`."""
    failure = ""
    inputs = {k: v for k, v in trip.items() if k != "note"}     # `note` is only shown on screen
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


if go:
    for key in ("run", "run_b", "trip_a", "trip_b", "preferred"):
        st.session_state.pop(key, None)
    st.session_state["trip_a"] = {"event": event, "origin": origin, "mode": mode, "party": int(party), "goal": goal}
    research(st.session_state["trip_a"], "run", t("Claude is researching live sources…"))

run = st.session_state.get("run")
trip = st.session_state.get("trip_a")     # "trip" itself is the form's key
if run:
    if trip:    # a second option for the same trip is optional: one plan works as before
        with st.expander(t("Compare with a second option for the same trip")):
            with st.form("option_b"):
                st.caption(t("Same event, starting point and group. Change how you travel, what matters most, or both."))
                f, g = st.columns(2)
                mode_b = MODES[mode_labels.index(f.selectbox(
                    t("How are you getting there?"), mode_labels, index=MODES.index(trip["mode"]), key="mode_b"
                ))]
                goal_b = GOALS[goal_labels.index(g.selectbox(
                    t("What matters most?"), goal_labels, index=(GOALS.index(trip["goal"]) + 1) % len(GOALS), key="goal_b"
                ))]
                note_b = st.text_input(
                    t("Anything else to change? (optional)"), max_chars=160, key="note_b",
                    placeholder=t("Arrive 15 minutes earlier  ·  Another lot, a longer walk is fine"),
                )
                go_b = st.form_submit_button(t("Build Option B"))
        if go_b:
            note_b = note_b.strip()
            if mode_b == trip["mode"] and goal_b == trip["goal"] and not note_b:
                st.warning(t("Change at least one thing to get a second option."))
            else:
                st.session_state.pop("run_b", None)
                st.session_state.pop("preferred", None)
                st.session_state["trip_b"] = {
                    **trip, "mode": mode_b, "goal": goal_b, "note": note_b,
                    "change": note_b or "travel mode and goal as given above",
                }
                research(st.session_state["trip_b"], "run_b", t("Claude is researching Option B…"))

    run_b, trip_b = st.session_state.get("run_b"), st.session_state.get("trip_b")
    shown, comparison = run, ""
    if run_b and trip and trip_b:
        comparison = render_comparison(run, run_b, trip, trip_b)
        if st.session_state.get("preferred") == OPTION_B:
            shown = run_b
        st.divider()
        st.markdown(f"#### {t('Full plan:')} {t(OPTION_B if shown is run_b else OPTION_A)}")
    with st.expander(t("How the agent got here ({} steps)").format(len(shown.steps))):
        for step in shown.steps:
            render_step(step)
    render_plan(shown, comparison)
