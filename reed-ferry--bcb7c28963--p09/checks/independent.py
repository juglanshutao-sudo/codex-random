"""Layered search from passenger data only, with separate time and success checks."""
from itertools import combinations
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DAYS = json.loads(subprocess.check_output(["node", "-p", "JSON.stringify(require('./engine.js').days)"], cwd=ROOT))
DEPTH = (4, 6, 8, 7, 5, 3)

def minimum(day, allow_wait=True, allow_empty=True):
    tickets = day["people"]
    # Each layer contains only schedules which have met every deadline so far.
    frontier = {(0, frozenset())}
    for t in range(max(p["due"] for p in tickets)):
        depth = DEPTH[(t + day["offset"]) % 6]
        arrivals = set()
        for bank, delivered in frontier:
            present = [i for i,p in enumerate(tickets) if i not in delivered and p["ready"] <= t and p["bank"] == bank]
            if allow_wait:
                arrivals.add((bank, delivered))
            for size in range(0 if allow_empty else 1, 3):
                for seats in combinations(present, size):
                    if 1 + sum(tickets[i]["weight"] for i in seats) <= depth:
                        arrivals.add((1-bank, delivered.union(seats)))
        frontier = set()
        for bank, delivered in arrivals:
            if len(delivered) == len(tickets):
                return t+1
            if all(i in delivered or p["due"] > t+1 for i,p in enumerate(tickets)):
                frontier.add((bank, delivered))
    return None

def independent_replay(day, report):
    bank, delivered = 0, set()
    for t, action in enumerate(report["actions"]):
        d = DEPTH[(t + day["offset"]) % 6]
        if action["type"] == "cross":
            ids = action["ids"]
            assert len(ids) == len(set(ids)) <= 2
            for i in ids:
                p = day["people"][i]
                assert i not in delivered and p["bank"] == bank and p["ready"] <= t < p["due"]
            draft = 1 + sum(day["people"][i]["weight"] for i in ids)
            assert draft <= d and draft == report["records"][t]["draft"]
            delivered.update(ids)
            bank = 1-bank
        else:
            assert action == {"type":"wait"}
        assert all(i in delivered or p["due"] > t+1 for i,p in enumerate(day["people"]))
    assert len(delivered) == len(day["people"])
    assert bank == report["result"]["bank"] and report["result"]["status"] == "won"

for i,d in enumerate(DAYS):
    log = json.loads((ROOT/"evidence"/f"day-{i+1}.json").read_text())
    independent_replay(d, log)
    optimum, no_wait, no_empty = minimum(d), minimum(d, allow_wait=False), minimum(d, allow_empty=False)
    assert optimum == len(log["actions"]) == [3,5,12][i]
    assert (i!=2 or (no_wait is None and no_empty is None))
    print(f'{d["title"]}: shortest={optimum}, no-wait={no_wait}, no-empty={no_empty}, exported run independently replayed')
