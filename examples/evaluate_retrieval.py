"""Measure retrieval on invented notes: what it finds, what it misses, and how long it takes.

The quality figures are the same on every run. The times depend on the computer.
The notes are few and made up, so this does not predict quality on real memories.
"""
import json
import statistics
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from agent_memory_framework.store import SQLiteMemory

NOTES = {
    "orchard": "The north orchard grows apples and is watered on Tuesday mornings",
    "orchard-tools": "Ladders for the orchard are kept in the red barn",
    "harbour": "The harbour ferry leaves at nine and returns before dusk",
    "harbour-fees": "Mooring fees at the harbour are paid to the office each month",
    "library": "The village library lends maps and closes early on Friday",
    "library-roof": "The library roof was repaired after the winter storm",
    "bakery": "The bakery sells rye bread and orders flour from the mill",
    "mill": "The mill wheel turns slowly when the river is low",
    "observatory": "The observatory telescope is cleaned before each meteor shower",
    "clinic": "The clinic doctor visits on Wednesday and keeps paper records",
    "theatre": "The theatre rehearses a new play every spring",
    "railway": "The railway signal box was painted green last summer",
}

# (kind, question, the note that answers it, or None if no note does)
QUESTIONS = (
    ("same words", "when is the orchard watered", "orchard"),
    ("same words", "where are the orchard ladders kept", "orchard-tools"),
    ("same words", "harbour ferry returns", "harbour"),
    ("same words", "mooring fees office", "harbour-fees"),
    ("same words", "library maps Friday", "library"),
    ("same words", "library roof repaired", "library-roof"),
    ("same words", "rye bread flour", "bakery"),
    ("same words", "observatory telescope", "observatory"),
    ("other word form", "ladder", "orchard-tools"),
    ("other word form", "repairing roofs", "library-roof"),
    ("other word form", "rehearsal", "theatre"),
    ("other word form", "telescopes", "observatory"),
    ("other wording", "fruit trees", "orchard"),
    ("other wording", "boat timetable", "harbour"),
    ("other wording", "physician appointment", "clinic"),
    ("other wording", "train station", "railway"),
    ("no answer stored", "volcano eruption", None),
    ("no answer stored", "submarine", None),
    ("no answer stored", "the price of silver", None),
)


def clock():
    """Give each note its own time, so that equal scores always sort the same way."""
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    while True:
        now += timedelta(seconds=1)
        yield now


def quality(folder):
    ticks = clock()
    store = SQLiteMemory(folder / "quality.sqlite3", clock=lambda: next(ticks))
    for name, text in NOTES.items():
        store.add("fixtures", text, source_ref=name)
    result = {}
    for kind, question, expected in QUESTIONS:
        found = [match.record.source_ref for match in store.search("fixtures", question, limit=3)]
        row = result.setdefault(kind, {"questions": 0, "right_first": 0, "right_in_top_3": 0})
        row["questions"] += 1
        if expected is None:
            row["right_first"] += not found
            row["right_in_top_3"] += not found
        else:
            row["right_first"] += found[:1] == [expected]
            row["right_in_top_3"] += expected in found
    return result


def search_times(folder, records, searches=50):
    store = SQLiteMemory(folder / f"times-{records}.sqlite3", max_records=records)
    texts = list(NOTES.values())
    now = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    store.restore("fixtures", [
        {"id": f"{number:032x}", "namespace": "fixtures", "text": f"{texts[number % len(texts)]} {number}",
         "source_ref": None, "created_at": now, "expires_at": None} for number in range(records)])
    times = []
    for number in range(searches):
        started = time.perf_counter()
        store.search("fixtures", QUESTIONS[number % len(QUESTIONS)][1])
        times.append((time.perf_counter() - started) * 1000)
    times.sort()
    return {"records": records, "median_ms": round(statistics.median(times), 2),
            "slowest_ms": round(times[-1], 2)}


def main():
    with TemporaryDirectory() as name:
        folder = Path(name)
        report = {"quality": quality(folder),
                  "search_times": [search_times(folder, records) for records in (100, 1000)]}
    print(json.dumps(report, indent=2))
    # Only this kind is promised: the search compares words, not meanings.
    row = report["quality"]["same words"]
    return int(row["right_first"] != row["questions"])


if __name__ == "__main__":
    sys.exit(main())
