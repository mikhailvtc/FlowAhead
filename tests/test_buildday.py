"""The Build Day parking example: cost of a stay, height check, declared demand, ranking, data hygiene."""

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import buildday  # noqa: E402
import crowd  # noqa: E402


def place(**over) -> dict:
    base = {"id": "x", "kind": "garage", "label": "X", "hourly": None, "daily_max": None, "flat": None,
            "evening_hourly": None, "height_ft": None, "source_url": ""}
    return {**base, **over}


def test_cost_is_prorated_and_capped_by_the_daily_maximum():
    assert buildday.visit_cost(place(hourly=4.0), "12:00", "14:30")["usd"] == 10.0
    capped = buildday.visit_cost(place(hourly=4.0, daily_max=15.0), "11:45", "18:00")
    assert capped["usd"] == 15.0 and capped["basis"] == "daily maximum"


def test_posted_table_and_weekend_rate():
    garage = place(tiers=[(1, 3.0), (2, 6.0), (6, 18.0), (8, 21.0), (24, 30.0)], weekend_12h=15.0)
    assert buildday.visit_cost(garage, "12:00", "13:30")["usd"] == 6.0               # the table is cheaper
    long_stay = buildday.visit_cost(garage, "11:45", "18:00")                        # 6 h 15 min on a Saturday
    assert long_stay["usd"] == 15.0 and long_stay["usd_high"] == 21.0          # two posted prices: a range
    assert "does not say which applies" in buildday.cost_basis(long_stay)
    assert buildday.money(long_stay["usd"], long_stay["usd_high"]) == "$15.00–$21.00"


def test_street_without_a_published_day_rate_stays_unknown_before_six():
    street = place(kind="street", evening_hourly=5.0)
    assert buildday.visit_cost(street, "12:00", "18:00")["usd"] is None
    assert buildday.visit_cost(street, "17:00", "19:00")["usd"] is None              # the day part is unknown
    assert buildday.visit_cost(street, "18:00", "20:00")["usd"] == 10.0              # fully inside the pilot window


def test_two_published_clearances_that_disagree():
    garage = place(height_ft=6.67, height_ft_high=8.17)
    assert buildday.fits(garage, 6.0) is True          # under both
    assert buildday.fits(garage, 7.5) is None          # between them: cannot tell
    assert buildday.fits(garage, 9.0) is False         # over both


def test_busiest_warning_needs_a_real_crowd():
    """A garage whose declared peak is a small share of its published capacity is not called crowded."""
    row = {"place": {"capacity": 428}, "forecast": {"peak": 38}}
    assert buildday.has_room(row) is True
    assert buildday.has_room({"place": {"capacity": 428}, "forecast": {"peak": 300}}) is False
    assert buildday.has_room({"place": {"capacity": None}, "forecast": {"peak": 5}}) is False


def test_tall_vehicle_is_not_sent_to_a_garage_with_unknown_clearance():
    rows = buildday.options("11:45", "18:00", 9.0, buildday.simulated_trips())
    assert rows[0]["fits"] is True and rows[0]["place"]["kind"] != "garage"


def test_a_few_cars_do_not_outweigh_the_price():
    rows = buildday.options("18:00", "20:00", 6.0, buildday.simulated_trips())    # an evening stay
    assert rows[0]["label"].startswith("545 WYN") and rows[0]["cost"]["usd"] == 6.0


def test_simulated_trips_are_named_in_the_text_for_the_agent():
    trips = buildday.simulated_trips()
    text = buildday.facts_for_agent(buildday.options("11:45", "18:00", 6.0, trips), "11:45", "18:00", 6.0)
    assert "SIMULATED demo trips" in text
    assert "SIMULATED" in crowd.summary_for_agent(crowd.counts(trips, buildday.APPROACHES, buildday.LOTS))


def test_confirmed_prices_rank_first():
    rows = buildday.options("11:45", "18:00", 6.0, buildday.simulated_trips())
    known = [r["cost"]["usd"] is not None for r in rows if r["fits"] is not False]
    assert known == sorted(known, reverse=True)
    assert rows[0]["label"].startswith("545 WYN") and rows[0]["cost"]["usd"] == 15.0


def test_flat_rate_wins_and_unknown_rate_stays_unknown():
    assert buildday.visit_cost(place(hourly=4.0, flat=12.0), "12:00", "18:00")["usd"] == 12.0
    unknown = buildday.visit_cost(place(), "12:00", "18:00")
    assert unknown["usd"] is None and buildday.money(unknown["usd"]) == "Unknown"


def test_evening_rate_applies_only_after_six():
    street = place(kind="street", hourly=2.0, evening_hourly=5.0)
    assert buildday.visit_cost(street, "12:00", "18:00")["usd"] == 12.0          # all before 6 PM
    assert buildday.visit_cost(street, "17:00", "19:00")["usd"] == 7.0           # one hour of each
    assert "after 6 PM" in buildday.visit_cost(street, "17:00", "19:00")["basis"]


def test_leaving_before_arriving_gives_no_cost():
    assert buildday.visit_cost(place(hourly=4.0), "18:00", "12:00")["usd"] is None


def test_height_check():
    assert buildday.fits(place(height_ft=6.5), 6.0) is True
    assert buildday.fits(place(height_ft=6.5), 7.0) is False
    assert buildday.fits(place(), 7.0) is None                      # a garage that does not publish it
    assert buildday.fits(place(kind="lot"), 9.0) is True            # open air


def test_simulated_trips_are_stable_and_labelled():
    a, b = buildday.simulated_trips(), buildday.simulated_trips()
    assert a == b and all(t["demo"] for t in a)
    assert {t["lot"] for t in a} <= set(buildday.LOTS)
    assert {t["approach"] for t in a} <= set(buildday.APPROACHES)
    assert all(t["leave"] > t["slot"] for t in a)


def test_presence_counts_cars_between_arrival_and_departure():
    lot = buildday.LOTS[0]
    trips = [
        {"lot": lot, "slot": "11:30", "leave": "14:00", "demo": False},
        {"lot": lot, "slot": "12:00", "leave": "", "demo": True},        # no departure: stays to the end
        {"lot": buildday.LOTS[1], "slot": "11:00", "leave": "18:00", "demo": False},
    ]
    assert buildday.present(trips, lot, "11:45") == 1
    assert buildday.present(trips, lot, "13:00") == 2
    assert buildday.present(trips, lot, "14:00") == 1                 # the first car has left
    f = buildday.forecast(trips, lot, "12:15")
    assert f["declared"] == 2 and f["simulated"] == 1 and f["at_arrival"] == 2 and f["peak"] == 2


def test_option_that_does_not_fit_goes_last_and_is_never_recommended():
    rows = buildday.options("11:45", "18:00", 99.0, buildday.simulated_trips())
    assert len(rows) == len(buildday.PLACES)
    misfits = [r for r in rows if r["fits"] is False]
    assert rows[-len(misfits):] == misfits if misfits else True
    best = buildday.advice(rows)["best"]
    assert best is None or best["fits"] is not False


def test_advice_offers_alternatives_to_the_busiest_choice():
    trips = buildday.simulated_trips()
    rows = buildday.options("11:45", "18:00", 6.0, trips)
    busiest = max(rows, key=lambda r: r["forecast"]["at_arrival"])
    adv = buildday.advice(rows, busiest["label"])
    if adv["best"] is not busiest:
        assert adv["why"] in ("busiest", "height", "score") and adv["alternatives"]
        assert busiest not in adv["alternatives"]
    assert buildday.advice(rows, "")["why"] == ""                    # nothing chosen: only the recommendation


def test_every_number_has_a_source():
    """A rate, clearance or capacity may be a number only together with the page it was read on."""
    for p in buildday.PLACES:
        if any(p.get(k) is not None for k in ("hourly", "daily_max", "flat", "evening_hourly", "height_ft", "capacity")):
            assert p["source_url"].startswith("https://"), p["label"]


def test_geodata_is_in_wynwood():
    geo = buildday.load_geo()
    assert geo, "wynwood_geo.json must ship with the app"
    venue = geo["venue"]
    assert 25.79 < venue["lat"] < 25.81 and -80.21 < venue["lon"] < -80.19
    for p in buildday.PLACES:
        w = buildday.walk(p)
        if w["meters"] is not None:                                   # located: must be a short walk
            assert w["meters"] < 1500, p["label"]
    assert any(buildday.street_paths(p["id"]) for p in buildday.PLACES if p["kind"] == "street")


def test_facts_for_agent_keep_unknown_and_sources():
    rows = buildday.options("11:45", "18:00", 6.0, [])
    text = buildday.facts_for_agent(rows, "11:45", "18:00", 6.0)
    assert "Live occupancy is not published" in text and len(text) < 4500
    assert all(p["label"] in text for p in buildday.PLACES)


def test_departure_is_stored_and_checked(tmp_path):
    db = tmp_path / "c.db"
    kw = {"path": db, "approaches": buildday.APPROACHES, "lots": buildday.LOTS}
    crowd.add_trip("Build Day", buildday.APPROACHES[0], buildday.LOTS[0], "11:50", 2, leave="18:10", **kw)
    assert crowd.real_trips("build day", path=db)[0]["leave"] == "18:00"
    with pytest.raises(ValueError):
        crowd.add_trip("Build Day", buildday.APPROACHES[0], buildday.LOTS[0], "12:00", 1, leave="11:00", **kw)
    with pytest.raises(ValueError):                                   # a stadium lot is not a Wynwood option
        crowd.add_trip("Build Day", buildday.APPROACHES[0], crowd.LOTS[0], "12:00", 1, **kw)


def test_board_ignores_trips_of_another_scenario():
    trips = [{"approach": crowd.APPROACHES[0], "lot": crowd.LOTS[0], "slot": "11:00", "party": 2, "demo": False}]
    c = crowd.counts(trips, buildday.APPROACHES, buildday.LOTS)
    assert c["cars"] == 0 and c["people"] == 0


def test_old_database_gets_the_departure_column(tmp_path):
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE trips (id INTEGER PRIMARY KEY, created REAL, event TEXT, approach TEXT,"
                " lot TEXT, slot TEXT, party INTEGER)")
    con.execute("INSERT INTO trips (created, event, approach, lot, slot, party) VALUES (0, 'game', ?, ?, '11:00', 2)",
                (crowd.APPROACHES[0], crowd.LOTS[0]))
    con.commit()
    con.close()
    assert crowd.real_trips("game", path=db)[0]["leave"] == ""
