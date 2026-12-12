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

st.set_page_config(page_title="FlowAhead", page_icon="🚦", layout="wide")


def render_step(step: planner.Step) -> None:
    if step.kind == "search":
        st.markdown(f"🔎 **Search:** {md(step.text)}")
    elif step.kind == "results":
        st.text(step.text)          # titles come from the web: plain text, no markdown
    elif step.kind == "read":
        st.markdown("📖 **Reading the page to confirm:**")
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
            f'{LEVEL_NAMES[h["level"]]}</div></div>'
        )
    return f'<div style="display:flex;gap:4px;flex-wrap:wrap">{"".join(cells)}</div>'


def big_number(label: str, value: str, size: str = "1.7rem") -> str:
    """A metric that wraps instead of truncating long values."""
    return (
        f'<div style="font-size:0.85rem;opacity:0.7">{html.escape(label)}</div>'
        f'<div style="font-size:{size};font-weight:600;line-height:1.3;margin-bottom:0.8rem">'
        f'{html.escape(flat(value) or "n/a")}</div>'
    )


def render_plan(run: planner.Run) -> None:
    plan = run.plan
    ev = plan["event"]
    if run.fake:
        st.warning("Demo stub is on (USE_FAKE_CLAUDE=1): placeholder data, no live calls were made.")

    st.subheader(md(ev["name"]) or "Your event")
    st.caption(" · ".join(md(x) for x in (ev["venue"], ev["date"], f"starts {ev['start_time']}") if x))
    att = plan.get("attendance") or {}
    st.markdown(f"👥 **Expected crowd:** {planner.attendance_line(att)}")
    if att.get("note"):
        st.text(att["note"])        # may quote the web: plain text, no markdown
    if att.get("source_url"):
        st.markdown(f"[Attendance source]({link_url(att['source_url'])})")
    st.success(md(plan["headline"]))

    notices = plan.get("official_notices") or []
    if notices:
        st.markdown("#### 🏛️ Official notices")
        shown = [
            {**n, **{k: md(n.get(k)) for k in ("agency", "title", "when", "where", "impact")},
             "source_url": link_url(n.get("source_url"))}
            for n in notices
        ]
        for line in official.notice_lines(shown):
            st.markdown(line)
        st.caption(
            "Government pages only. Motorcade routes are never published: only announced restrictions are shown."
        )

    c1, c2, c3, c4 = st.columns([1, 1, 1, 2])
    c1.markdown(big_number("Leave by", plan["leave_by"]), unsafe_allow_html=True)
    c2.markdown(big_number("Arrive by", plan["arrive_by"]), unsafe_allow_html=True)
    c3.markdown(big_number("Travel time (estimate)", plan["travel_time_estimate"]), unsafe_allow_html=True)
    c4.markdown(big_number("Park / drop-off", plan["parking"]["recommendation"], size="1.1rem"), unsafe_allow_html=True)

    left, right = st.columns(2)
    left.markdown(f"**Parking details**\n\n{md(plan['parking']['details'])}")
    right.markdown(f"**Route advice**\n\n{md(plan['route_advice'])}")

    if plan["congestion_by_hour"]:
        st.markdown("#### Expected road load near the venue")
        st.markdown(congestion_strip(plan["congestion_by_hour"]), unsafe_allow_html=True)
        st.caption(
            "Claude's estimate from event size, timing and the sources below. "
            "It is not measured traffic. Hover a block to see the reasoning."
        )
        with st.expander("Why these levels"):
            for h in plan["congestion_by_hour"]:
                st.markdown(f"- **{md(h['hour'])}** ({LEVEL_NAMES[h['level']]}): {md(h['why'])}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Your timeline")
        for t in plan["timeline"]:
            icon = "🚗" if t["kind"] == "you" else "🏟️"
            st.markdown(f"{icon} **{md(t['time'])}** {md(t['what'])}")
        st.caption("🚗 your steps · 🏟️ official schedule")
    with right:
        st.markdown("#### What could go wrong")
        if not plan["risks"]:
            st.write("No specific risks found.")
        for r in plan["risks"]:
            link = f" [source]({link_url(r['source_url'])})" if r["source_url"] else ""
            st.markdown(f"{SEVERITY_ICONS[r['severity']]} **{md(r['title'])}**: {md(r['detail'])}{link}")
        if plan["other_events"]:
            st.markdown("#### Also happening that day")
            for e in plan["other_events"]:
                link = f" [source]({link_url(e['source_url'])})" if e["source_url"] else ""
                crowd = f", about {e['expected_people']:,} people" if e.get("expected_people") else ""
                st.markdown(
                    f"🟣 **{md(e['name'])}** ({md(e['when'])}, {md(e['where'])}{crowd}): {md(e['impact'])}{link}"
                )

    if plan["assumptions"]:
        with st.expander("Assumptions and what could not be confirmed"):
            for a in plan["assumptions"]:
                st.markdown(f"- {md(a)}")

    st.markdown("#### Sources")
    if not plan["sources"]:
        st.write("No sources.")
    for i, s in enumerate(plan["sources"], 1):
        badge = " 🏛️ official" if official.is_official(s["url"]) else ""
        st.markdown(f"{i}. [{md(s['title'])}]({link_url(s['url'])}){badge}: {md(s['used_for'])}")

    st.download_button(
        "Download plan (Markdown)",
        planner.plan_to_markdown(plan),
        file_name="flowahead-arrival-plan.md",
        mime="text/markdown",
    )
    if not run.fake:
        st.caption(f"{run.model} · {run.tool_calls} web lookups · {run.seconds:.0f}s")


st.title("🚦 FlowAhead")
st.caption(
    "Know the jam before it happens. Tell us where you are going: Claude researches the live web with Tavily "
    "(official schedules, parking, closures, other events that day) and builds your arrival plan with sources."
)

fake_mode = os.getenv("USE_FAKE_CLAUDE") == "1"
missing = [k for k in ("ANTHROPIC_API_KEY", "TAVILY_API_KEY") if not os.getenv(k)]
if missing and not fake_mode:
    st.error(f"Missing in .env: {', '.join(missing)}. For an offline demo set USE_FAKE_CLAUDE=1.")
    st.stop()

with st.form("trip"):
    a, b = st.columns([3, 2])
    event = a.text_input("Event", value=DEFAULT_EVENT, max_chars=300)
    origin = b.text_input("Starting from (a neighborhood is enough)", value="Sunny Isles Beach", max_chars=120)
    c, d, e = st.columns([2, 1, 2])
    mode = c.selectbox("How are you getting there?", MODES)
    party = d.number_input("People in your group", min_value=1, max_value=12, value=2)
    goal = e.selectbox("What matters most?", GOALS)
    go = st.form_submit_button("Plan my arrival", type="primary")

if go:
    st.session_state.pop("run", None)
    failure = ""
    with st.status("Claude is researching live sources…", expanded=True) as status:
        try:
            result = planner.plan_arrival(event, origin, mode, int(party), goal, on_step=render_step)
        except planner.PlannerError as exc:
            status.update(label="Could not build the plan", state="error", expanded=False)
            failure = str(exc)
        else:
            st.session_state["run"] = result
            st.rerun()
    if failure:
        st.error(failure)   # outside the status box so it stays visible

run = st.session_state.get("run")
if run:
    with st.expander(f"How the agent got here ({len(run.steps)} steps)"):
        for step in run.steps:
            render_step(step)
    render_plan(run)
