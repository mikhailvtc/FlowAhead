"""Declared trips: storage, slots, counts and the text handed to the agent."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import crowd  # noqa: E402


def test_slot_rounds_down_to_quarter_hour():
    assert crowd.slot_of("11:52") == "11:45"
    assert crowd.slot_of("11:00") == "11:00"


def test_trips_are_stored_per_event(tmp_path):
    db = tmp_path / "c.db"
    crowd.add_trip("Game A", crowd.APPROACHES[1], crowd.LOTS[0], "11:40", 3, path=db)
    crowd.add_trip("  game   a ", crowd.APPROACHES[1], crowd.LOTS[0], "11:44", 2, path=db)
    crowd.add_trip("Game B", crowd.APPROACHES[0], crowd.LOTS[2], "10:00", 1, path=db)
    trips = crowd.real_trips("GAME A", path=db)
    assert len(trips) == 2 and {t["slot"] for t in trips} == {"11:30"}
    c = crowd.counts(trips)
    assert c["by_slot"][crowd.APPROACHES[1]]["11:30"] == 2
    assert c["by_lot"][crowd.LOTS[0]] == 2 and c["people"] == 5 and c["demo"] == 0


def test_unknown_choice_is_refused(tmp_path):
    with pytest.raises(ValueError):
        crowd.add_trip("Game", crowd.UNDECIDED, crowd.LOTS[0], "11:00", 1, path=tmp_path / "c.db")


def test_no_database_means_no_trips(tmp_path):
    assert crowd.real_trips("Game", path=tmp_path / "missing.db") == []


def test_demo_is_stable_and_labelled():
    a, b = crowd.demo_trips(), crowd.demo_trips()
    assert a == b and all(t["demo"] for t in a)
    c = crowd.counts(a)
    text = crowd.summary_for_agent(c)
    assert "demo data" in text and "not counted" in text


def test_empty_board_gives_agent_nothing():
    assert crowd.summary_for_agent(crowd.counts([])) == ""
