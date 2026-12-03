"""Independent assignment-compatibility oracle and bounded comparative trials."""
import itertools
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import Invalid, Network, load
from game import check
from dispatch import replay


def oracle(raw):
    """Enumerate worlds' legal schedules; select one per world pairwise compatible."""
    h, links, controls = raw["horizon"], raw["links"], raw["controls"]
    options = []
    for durations in itertools.product(*(range(x["min"], x["max"]+1) for x in links)):
        candidates = []
        for assignment in itertools.product(range(h+1), repeat=len(controls)):
            events = dict(zip(controls, assignment))
            events["Z"] = 0
            for _ in links:
                for l, d in zip(links, durations):
                    if l["start"] in events:
                        events[l["event"]] = events[l["start"]] + d
            if max(events.values()) > h:
                continue
            if any(not r["min"] <= events[r["to"]] - events[r["from"]] <= r["max"] for r in raw["rules"]):
                continue
            transcript = []
            for t in range(h+1):
                signals = frozenset(l["event"] for l in links if events[l["event"]] == t)
                actions = frozenset(c for c in controls if events[c] == t)
                transcript.append((signals, actions))
            candidates.append(transcript)
        options.append(candidates)

    def compatible(a, b):
        for (sig_a, act_a), (sig_b, act_b) in zip(a, b):
            if sig_a != sig_b:
                return True  # their observation histories are now distinguishable forever
            if act_a != act_b:
                return False
        return True

    def select(i, earlier):
        if i == len(options):
            return True
        return any(all(compatible(c, p) for p in earlier) and select(i+1, earlier+[c])
                   for c in options[i])

    return all(options), select(0, [])


def audit_run(raw, run):
    schedule = {"Z": 0}
    assert len(run["trace"]) == raw["horizon"]+1
    for tick, row in enumerate(run["trace"]):
        assert row["tick"] == tick
        for event in row["observe"] + row["act"]:
            assert event not in schedule
            schedule[event] = tick
    assert set(schedule) == {"Z", *raw["controls"], *(l["event"] for l in raw["links"])}
    for link in raw["links"]:
        elapsed = schedule[link["event"]] - schedule[link["start"]]
        assert elapsed == run["durations"][link["event"]]
        assert link["min"] <= elapsed <= link["max"]
    for rule in raw["rules"]:
        gap = schedule[rule["to"]] - schedule[rule["from"]]
        assert rule["min"] <= gap <= rule["max"]
    assert schedule == run["times"]


def random_cases():
    rng = random.Random(331107)
    for i in range(120):
        h = rng.choice([2, 3, 4])
        controls = ["A", "B"][:rng.randint(1, 2)]
        links = [{"event": "L", "start": rng.choice(["Z", "A"]), "min": 1, "max": 2}]
        if i % 3 == 0:
            links.append({"event": "R", "start": rng.choice(["Z", "A", "L"]), "min": 1, "max": 2})
        all_names = ["Z", *controls, *(l["event"] for l in links)]
        rules = []
        for k in range(rng.randint(1, 3)):
            a, b = rng.sample(all_names, 2)
            lo = rng.randint(-2, 1)
            rules.append({"id": f"W{k}", "from": a, "to": b, "min": lo, "max": rng.randint(lo, 2)})
        yield dict(name=f"seed331107_case{i}", horizon=h, controls=controls, links=links, rules=rules)


def trial(raw):
    net = Network(raw)
    weak, online = oracle(raw)
    report = check(net)
    assert report["every_scenario_feasible"] == weak, raw
    assert report["status"] == ("CONTROLLABLE" if online else "UNCONTROLLABLE"), raw
    count = 0
    if online:
        for w in net.scenarios():
            run = replay(net, report, dict(zip(net.events, w)))
            audit_run(raw, run)
            count += 1
    return dict(network=raw, weak=weak, oracle_online=online, status=report["status"],
                schedules_checked=net.search_slots(), game_work=report["game_work_units"], audited_replays=count)


def main():
    cases = [load(p) for p in sorted((ROOT/"examples").glob("*.json"))] + list(random_cases())
    rows = [trial(raw) for raw in cases]
    counts = dict(cases=len(rows), controllable=sum(r["oracle_online"] for r in rows),
                  weak_only=sum(r["weak"] and not r["oracle_online"] for r in rows),
                  infeasible=sum(not r["weak"] for r in rows),
                  audited_replays=sum(r["audited_replays"] for r in rows))
    print(json.dumps({"summary": counts, "cases": rows}, indent=2))


if __name__ == "__main__":
    main()
