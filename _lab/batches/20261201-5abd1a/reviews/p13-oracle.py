"""Independent integer-ticket exhaustive tree oracle for ParcelVote."""
import argparse
import copy
from fractions import Fraction
import importlib.util
import json
import random
import sys

p = argparse.ArgumentParser()
p.add_argument("module")
spec = importlib.util.spec_from_file_location("parcelvote_reviewed", p.parse_args().module)
pv = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = pv
spec.loader.exec_module(pv)


def trial(rng, n):
    names = list("ABCDE"[:n])
    ballots, tickets = [], []
    for _ in range(rng.randrange(15)):
        rank = rng.sample(names, rng.randrange(n+1))
        k = rng.randint(1, 10)
        ballots.append({"rank": rank, "weight": str(Fraction(k, 6))})
        tickets.extend([rank] * k)
    raw = json.dumps({"candidates": names, "ballots": ballots}).encode()
    profile = pv.parse(raw)
    cert = pv.count(profile, 100)
    outcomes = set()
    nodes = set()
    def walk(live):
        key = format(sum(1 << names.index(c) for c in live), "x")
        node = cert["nodes"][key]
        nodes.add(key)
        tally = {c: 0 for c in live}
        choices = [next((c for c in t if c in live), None) for t in tickets]
        for c in choices:
            if c is not None:
                tally[c] += 1
        active = sum(tally.values())
        assert node["counts"] == {k:str(Fraction(v,6)) for k,v in tally.items()}
        assert node["exhausted"] == str(Fraction(len(tickets)-active, 6))
        winners = [c for c,v in tally.items() if v*2>active]
        if not active or winners:
            outcomes.add(winners[0] if winners else None)
            assert not node["edges"]
            assert node["winner"] == (winners[0] if winners else None)
            return
        drops = {c for c in live if tally[c] == min(tally.values())}
        assert {e["drop"] for e in node["edges"]} == drops
        for edge in node["edges"]:
            c = edge["drop"]
            remain = live - {c}
            dests = [next((v for v in t if v in remain), None)
                     for t,cho in zip(tickets,choices) if cho == c]
            flows = {v: str(Fraction(dests.count(v), 6)) for v in set(dests)}
            assert {f["to"]:f["weight"] for f in edge["transfers"]} == flows
            walk(remain)
    walk(set(names))
    assert set(cert["nodes"]) == nodes
    winners = outcomes - {None}
    assert set(cert["confirmed"]) == winners and cert["no_active_terminal"] == (None in outcomes)
    for limit in (1, 2, 3):
        small = pv.count(profile, limit)
        assert set(small["confirmed"]) <= winners <= set(small["possible_upper"])
        pv.verify(profile, small)
    bad = copy.deepcopy(cert)
    bad["nodes"][cert["root"]]["exhausted"] = "-7"
    try:
        pv.verify(profile, bad)
    except ValueError:
        pass
    else:
        raise AssertionError("tampered certificate accepted")

rng = random.Random(1213)
for i in range(400):
    trial(rng, 1 + i % 5)
print("400 seeded profiles, exhaustive tie trees, exact sixth-ticket tally/flow/exhaustion, 1200 limited certificates, 400 rejected corruptions")
