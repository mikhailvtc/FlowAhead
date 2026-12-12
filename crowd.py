"""Declared trips: people say in advance which approach, parking and arrival time they plan, everyone sees the
sum, and later drivers (and the agent) can pick a less loaded option.

Only FlowAhead users are counted: drivers who did not declare a trip are invisible, and the screen says so.
Demo trips are generated in memory, never stored, and always labelled as demo.
"""

from __future__ import annotations

import random
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "crowd.db"
UNDECIDED = "Not decided yet: advise me"

# Hard Rock Stadium, from hardrockstadium.com/parking/dolphins (lot zones) and fan guides (approaches).
APPROACHES = [
    "Florida's Turnpike → NW 199th St",
    "I-95 → NW 199th St (from the east)",
    "NW 27th Ave (from the south)",
    "I-75 / Palmetto (from the west)",
]
LOTS = [
    "Orange lots 1, 2, 3, 5A, 6 (inner, prepaid)",
    "Black North / South / East (inner, prepaid)",
    "Yellow lots 13/14–18 (prepaid)",
    "Gray lots 30–33 (prepaid)",
    "Park & Ride Lot 70 + shuttle (Seminole Hard Rock)",
    "Park & Ride Lot 95 + shuttle (Golden Glades)",
    "Rideshare drop-off, Lot 44 (NW 199th St)",
]
SLOT_MINUTES = 15


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=5)
    con.execute(
        "CREATE TABLE IF NOT EXISTS trips (id INTEGER PRIMARY KEY, created REAL, event TEXT, approach TEXT,"
        " lot TEXT, slot TEXT, party INTEGER, leave TEXT DEFAULT '')"
    )
    if "leave" not in {row[1] for row in con.execute("PRAGMA table_info(trips)")}:
        try:        # a database made before departures were stored
            con.execute("ALTER TABLE trips ADD COLUMN leave TEXT DEFAULT ''")
        except sqlite3.OperationalError:
            pass    # another connection added it a moment ago
    return con


def event_key(event: str) -> str:
    return " ".join(str(event or "").casefold().split())[:300]


def slot_of(hhmm: str) -> str:
    """Round a clock time down to its 15-minute slot, as "HH:MM"."""
    t = datetime.strptime(hhmm, "%H:%M")
    return t.replace(minute=t.minute - t.minute % SLOT_MINUTES).strftime("%H:%M")


def add_trip(
    event: str, approach: str, lot: str, arrive: str, party: int, path: Path | None = None,
    leave: str = "", approaches: list[str] | None = None, lots: list[str] | None = None,
) -> None:
    """`approaches` and `lots` are the choices of the event's scenario; the stadium ones by default.
    `leave` is the planned departure time, kept only by scenarios that ask for it."""
    if approach not in (approaches or APPROACHES) or lot not in (lots or LOTS):
        raise ValueError("Choose an approach and a parking option from the list.")
    if leave and slot_of(leave) <= slot_of(arrive):
        raise ValueError("The departure time must be later than the arrival time.")
    with _connect(path or DB_PATH) as con:
        con.execute(
            "INSERT INTO trips (created, event, approach, lot, slot, party, leave) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (time.time(), event_key(event), approach, lot, slot_of(arrive), max(1, min(int(party), 12)),
             slot_of(leave) if leave else ""),
        )


def real_trips(event: str, path: Path | None = None) -> list[dict]:
    path = path or DB_PATH
    if not path.exists():
        return []
    with _connect(path) as con:
        rows = con.execute(
            "SELECT approach, lot, slot, party, leave FROM trips WHERE event = ?", (event_key(event),)
        ).fetchall()
    return [
        {"approach": a, "lot": lot, "slot": s, "party": p, "leave": leave or "", "demo": False}
        for a, lot, s, p, leave in rows
    ]


def demo_trips(start: str = "13:00", n: int = 420) -> list[dict]:
    """A fixed, plausible-looking crowd: most people take the obvious approach and the inner lots right
    before the start, which is exactly the pile-up the board is meant to reveal."""
    rng = random.Random(42)
    kickoff = datetime.strptime(start, "%H:%M")
    approach_w = [0.22, 0.43, 0.25, 0.10]
    lot_w = [0.30, 0.10, 0.25, 0.12, 0.08, 0.05, 0.10]
    trips = []
    for _ in range(n):
        minutes_before = max(0, min(240, int(rng.gauss(85, 40))))
        arrive = (kickoff - timedelta(minutes=minutes_before)).strftime("%H:%M")
        trips.append({
            "approach": rng.choices(APPROACHES, approach_w)[0],
            "lot": rng.choices(LOTS, lot_w)[0],
            "slot": slot_of(arrive),
            "party": rng.choice([1, 2, 2, 2, 3, 4, 4, 5]),
            "demo": True,
        })
    return trips


def counts(trips: list[dict], approaches: list[str] | None = None, lots: list[str] | None = None) -> dict:
    """Cars per approach and slot, cars per lot, and totals. Trips outside the given choices are ignored."""
    by_slot: dict[str, dict[str, int]] = {a: {} for a in (approaches or APPROACHES)}
    by_lot = {lot: 0 for lot in (lots or LOTS)}
    trips = [t for t in trips if t["approach"] in by_slot and t["lot"] in by_lot]
    for t in trips:
        by_slot[t["approach"]][t["slot"]] = by_slot[t["approach"]].get(t["slot"], 0) + 1
        by_lot[t["lot"]] += 1
    slots = sorted({t["slot"] for t in trips})
    return {
        "slots": slots,
        "by_slot": by_slot,
        "by_lot": by_lot,
        "cars": len(trips),
        "people": sum(t["party"] for t in trips),
        "demo": sum(1 for t in trips if t["demo"]),
    }


def summary_for_agent(c: dict, top: int = 6) -> str:
    """The declared load as plain lines for Claude's request. Empty when nobody declared a trip."""
    if not c["cars"]:
        return ""
    peaks = sorted(
        ((n, a, s) for a, row in c["by_slot"].items() for s, n in row.items()), reverse=True
    )[:top]
    lots = sorted(((n, lot) for lot, n in c["by_lot"].items()), reverse=True)
    lines = [
        f"DECLARED TRIPS BY FLOWAHEAD USERS: {c['cars']} cars, {c['people']} people"
        + (f" ({c['demo']} of them are simulated demo data)" if c["demo"] else "")
        + ". Drivers who did not declare are not counted.",
        "Busiest approach slots (cars arriving in that 15-minute slot): "
        + "; ".join(f"{a} at {s}: {n}" for n, a, s in peaks),
        "Cars declared per parking option: " + "; ".join(f"{lot}: {n}" for n, lot in lots),
        "Use these declared plans to steer the user away from the busiest approach, lot and slot when a "
        "reasonable alternative exists, and say in `assumptions` that this is declared intent, not measured "
        "traffic"
        + (f", and that {c['demo']} of the {c['cars']} trips are SIMULATED demo trips, not real users." if c["demo"] else "."),
    ]
    return "\n".join(lines)
