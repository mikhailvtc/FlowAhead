"""Tests for planner.py. No network: only the pure functions and the offline stub."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import planner  # noqa: E402

SEEN = "https://www.hardrockstadium.com/parking/dolphins"
UNSEEN = "https://example.com/made-up"


def raw_plan(**overrides) -> dict:
    plan = {
        "event": {"name": "Game", "venue": "Stadium", "date": "Dec 13", "start_time": "1:00 PM"},
        "attendance": {"people": 65000, "basis": "capacity", "note": "venue capacity", "source_url": SEEN},
        "headline": "Leave by 9:15 AM.",
        "leave_by": "9:15 AM",
        "arrive_by": "10:15 AM",
        "travel_time_estimate": "45-60 min",
        "parking": {"recommendation": "Lot 70", "details": "Prepaid only."},
        "route_advice": "Take I-95.",
        "timeline": [{"time": "9:15 AM", "what": "Leave", "kind": "you"}],
        "congestion_by_hour": [{"hour": "11 AM", "level": 9, "why": "peak"}, {"hour": "noon", "level": "x", "why": ""}],
        "risks": [{"title": "Sold out", "detail": "Lots are full.", "severity": "extreme", "source_url": UNSEEN}],
        "other_events": [{"name": "Match", "when": "3:30 PM", "where": "Elsewhere", "impact": "some", "source_url": SEEN}],
        "official_notices": [],
        "assumptions": ["No live traffic."],
        "sources": [
            {"url": SEEN, "title": "Parking", "used_for": "lots"},
            {"url": UNSEEN, "title": "Invented", "used_for": "nothing"},
        ],
    }
    plan.update(overrides)
    return plan


def test_clean_plan_keeps_only_urls_the_tools_returned():
    plan = planner.clean_plan(raw_plan(), {SEEN})
    assert [s["url"] for s in plan["sources"]] == [SEEN]
    assert plan["risks"][0]["source_url"] == ""
    assert plan["other_events"][0]["source_url"] == SEEN


def test_clean_plan_normalises_levels_and_severity():
    plan = planner.clean_plan(raw_plan(), {SEEN})
    assert plan["congestion_by_hour"] == [{"hour": "11 AM", "level": 5, "why": "peak"}]   # clamped, bad row dropped
    assert plan["risks"][0]["severity"] == "medium"


def test_clean_plan_survives_missing_sections():
    plan = planner.clean_plan({"headline": "Go early."}, set())
    assert plan["timeline"] == [] and plan["sources"] == [] and plan["official_notices"] == []
    assert plan["attendance"]["basis"] == "unknown"
    assert "Go early." in planner.plan_to_markdown(plan)


def test_clean_plan_rejects_a_plan_without_headline():
    with pytest.raises(planner.PlannerError):
        planner.clean_plan({"headline": ""}, set())


def test_attendance_without_a_fetched_source_is_only_an_estimate():
    plan = planner.clean_plan(raw_plan(attendance={"people": "65,000", "basis": "reported", "source_url": UNSEEN}), {SEEN})
    assert plan["attendance"]["people"] == 65000
    assert plan["attendance"]["basis"] == "estimate"


def test_plan_problems_flags_leaked_markup_and_empty_sections():
    leaked = raw_plan(route_advice='Go north.</route_advice> <parameter name="timeline">[]', timeline=[])
    problems = planner.plan_problems(leaked)
    assert any("route_advice" in p for p in problems)
    assert any("timeline" in p for p in problems)
    assert planner.plan_problems(raw_plan()) == []


def test_leaked_markup_is_cut_from_text():
    plan = planner.clean_plan(raw_plan(route_advice="Go north.</route_advice> junk"), {SEEN})
    assert plan["route_advice"] == "Go north."


def test_offline_stub_returns_a_complete_plan(monkeypatch):
    monkeypatch.setenv("USE_FAKE_CLAUDE", "1")
    steps = []
    run = planner.plan_arrival("Any event", "Anywhere", "Car", 2, "On time", on_step=steps.append)
    assert run.fake and steps
    expected = set(planner.clean_plan(raw_plan(), {SEEN}))
    assert expected <= set(run.plan)        # the stub has every key the screen reads
    assert planner.plan_to_markdown(run.plan)


def test_empty_input_is_refused_before_any_call():
    with pytest.raises(planner.PlannerError):
        planner.plan_arrival("  ", "Sunny Isles", "Car", 2, "On time")


class StubExtract:
    """First read fails for the PDF; the in-depth retry succeeds."""

    def __init__(self):
        self.calls = []

    def extract(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs.get("extract_depth") == "advanced":
            return {"results": [{"url": u, "raw_content": "Turnpike closed 3 PM to 7 PM"} for u in kwargs["urls"]]}
        return {"results": [], "failed_results": [{"url": u, "error": "unreadable"} for u in kwargs["urls"]]}


def test_extract_retries_failed_pages_in_depth():
    tv, seen, steps = StubExtract(), set(), []
    pdf = "https://floridasturnpike.com/advisory.pdf"
    out = planner.run_tool(tv, "tavily_extract", {"urls": [pdf], "query": "closures"}, seen, lambda k, t: steps.append(k))
    assert len(tv.calls) == 2 and tv.calls[1]["extract_depth"] == "advanced"
    assert "Turnpike closed 3 PM to 7 PM" in out
    assert pdf in seen and "error" not in steps
    assert out.startswith(planner.UNTRUSTED)
