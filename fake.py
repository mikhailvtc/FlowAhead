"""Offline stub used when USE_FAKE_CLAUDE=1: no API calls, canned placeholder data.

It exists so the screen can be shown without credits or network. Nothing in it is a real finding.
"""

from __future__ import annotations

PLACEHOLDER = "placeholder (demo stub)"


def fake_run(run, emit, alternative: bool = False):
    emit("search", "Hard Rock Stadium parking lots opening time game day")
    emit("results", "Demo stub: no live search was made.")
    emit("thought", "Demo stub: with real keys Claude decides here what to read next.")
    run.fake = True
    run.plan = {
        "event": {"name": "Demo event", "venue": "Demo venue", "date": "Demo date", "start_time": "1:00 PM"},
        "attendance": {"people": 65000, "basis": "estimate", "note": PLACEHOLDER, "source_url": ""},
        "headline": "Demo stub: this is placeholder text, not a real recommendation.",
        "leave_by": "10:15 AM",
        "arrive_by": "11:15 AM",
        "travel_time_estimate": "45-60 min (placeholder)",
        "parking": {"recommendation": "Remote lot + shuttle", "details": PLACEHOLDER},
        "route_advice": PLACEHOLDER,
        "timeline": [
            {"time": "10:15 AM", "what": "Leave", "kind": "you"},
            {"time": "11:00 AM", "what": "Gates open (placeholder)", "kind": "official"},
            {"time": "1:00 PM", "what": "Start", "kind": "official"},
        ],
        "congestion_by_hour": [
            {"hour": h, "level": lvl, "why": PLACEHOLDER}
            for h, lvl in [("9 AM", 1), ("10 AM", 2), ("11 AM", 4), ("12 PM", 5), ("1 PM", 3), ("2 PM", 1),
                           ("3 PM", 1), ("4 PM", 4), ("5 PM", 5), ("6 PM", 2)]
        ],
        "risks": [{"title": "Demo risk", "detail": PLACEHOLDER, "severity": "medium", "source_url": ""}],
        "other_events": [],
        "official_notices": [],
        "assumptions": ["Demo stub: all values on this screen are placeholders."],
        "sources": [],
    }
    if alternative:     # second option of a comparison: other placeholders, so the table has a difference
        run.plan.update(leave_by="9:45 AM", arrive_by="10:45 AM")
        run.plan["parking"] = {"recommendation": "On-site lot, prepaid pass", "details": PLACEHOLDER}
        run.plan["timeline"][0]["time"] = "9:45 AM"
    emit("done", "Plan ready (demo stub).")
    return run
