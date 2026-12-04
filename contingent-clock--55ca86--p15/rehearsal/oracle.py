"""Exhaustive reference for the five-tick card rehearsal. Standard library only.

Each assignment chooses one legal complete schedule per hidden world. It is
executable if identical visible histories prescribe identical current actions.
Past actions need no separate key: by induction, identical observations give
identical earlier actions for any assignment that passes all ticks. Counts
refer only to reachable histories; off-path choices are never enumerated.
"""
import argparse
from dataclasses import dataclass
from itertools import combinations, product
import json
from math import prod
from pathlib import Path


SIGNALS = ("Proof", "Go")
ACTIONS = ("Cut", "Beat")
TICKS = range(5)
MODES = ("observe_then_act", "act_then_observe", "clock_only")
CASES = ("post", "exact-lead", "wide-lead", "late-proof")


@dataclass
class World:
    label: str
    signals: dict
    observations: tuple
    schedules: list


def worlds_for(network):
    links = {link["event"]: link for link in network["links"]}
    if (network["horizon"] != 4 or set(network["controls"]) != set(ACTIONS)
            or set(links) != set(SIGNALS) or len(network["links"]) != 2
            or any(link["start"] != "Z" for link in links.values())):
        raise ValueError("oracle expects two independent origin signals, Cut/Beat and H=4")
    domains = [range(links[k]["min"], links[k]["max"] + 1) for k in SIGNALS]
    # This reference deliberately enumerates complete assignments, not a solver
    # for arbitrary large input. These are the two domains of the frozen drill.
    if list(domains[0]) not in ([1, 2], [1, 2, 3]) or list(domains[1]) != [2, 3]:
        raise ValueError("signal windows must match the card rehearsal")
    worlds = []
    for arrivals in product(*domains):
        signals = dict(zip(SIGNALS, arrivals))
        label = ",".join(f"{k}={v}" for k, v in signals.items())
        obs = tuple(tuple(sorted(k for k in signals if signals[k] == t)) for t in TICKS)
        schedules = []
        for cut, beat in product(TICKS, repeat=2):
            times = {"Z": 0, **signals, "Cut": cut, "Beat": beat}
            if all(r["min"] <= times[r["to"]] - times[r["from"]] <= r["max"]
                   for r in network["rules"]):
                schedules.append((cut, beat))
        worlds.append(World(label, signals, obs, schedules))
    return worlds


def prefix(world, tick, mode):
    if mode == "clock_only":
        return ()
    return world.observations[:tick + (mode == "observe_then_act")]


def action(times, tick):
    return tuple(k for k, at in zip(ACTIONS, times) if at == tick)


def policy_counts(worlds, mode):
    # Equal histories impose pairwise equalities on this tick's action set.
    constraints = [(i, j, t) for t in TICKS for i, j in combinations(range(len(worlds)), 2)
                   if prefix(worlds[i], t, mode) == prefix(worlds[j], t, mode)]
    count = 0
    sample = None
    for assigned in product(*(w.schedules for w in worlds)):
        if all(action(assigned[i], t) == action(assigned[j], t) for i, j, t in constraints):
            count += 1
            if sample is None:
                sample = {w.label: dict(zip(ACTIONS, times)) for w, times in zip(worlds, assigned)}
    result = {"compatible_assignments": count, "sample": sample}
    if count == 0:
        empty = [w.label for w in worlds if not w.schedules]
        if empty:
            result["infeasible_worlds"] = empty
        else:
            # A disjoint pair certifies failure without relying on a chosen schedule.
            # Choose earliest tick, preferring a wholly silent shared prefix.
            for i, j, t in sorted(constraints, key=lambda c: (
                    c[2], any(prefix(worlds[c[0]], c[2], mode)))):
                a, b = worlds[i], worlds[j]
                left = {action(s, t) for s in a.schedules}
                right = {action(s, t) for s in b.schedules}
                if left.isdisjoint(right):
                    result["conflict"] = {"tick": t, "visible_prefix": prefix(a, t, mode),
                                          "allowed_actions": {a.label: sorted(left), b.label: sorted(right)}}
                    break
    return result


def silence_deductions(worlds):
    """Where just hearing nothing determines the time of a still-future signal."""
    found = []
    for t in TICKS:
        histories = sorted({w.observations[:t] for w in worlds})
        for past in histories:
            before = [w for w in worlds if w.observations[:t] == past]
            silent = [w for w in before if not w.observations[t]]
            for name in SIGNALS:
                possible = {w.signals[name] for w in before}
                remaining = {w.signals[name] for w in silent}
                if len(possible) > 1 and len(remaining) == 1 and min(remaining) > t:
                    found.append({"tick": t, "visible_prefix": past + ((),), "signal": name,
                                  "before": sorted(possible), "after": sorted(remaining),
                                  "remaining_worlds": [w.label for w in silent]})
    return found


def audit(path):
    worlds = worlds_for(json.loads(path.read_text(encoding="utf-8")))
    offline = prod(len(w.schedules) for w in worlds)
    if offline > 100_000:
        raise ValueError("outside the rehearsal oracle's complete-assignment budget")
    return {"schedules_tested": len(worlds) * len(TICKS) ** 2,
            "worlds": {w.label: {"observations": w.observations,
                                 "legal_times": [dict(zip(ACTIONS, s)) for s in w.schedules]}
                       for w in worlds},
            "clairvoyant_assignments": offline,
            "models": {mode: policy_counts(worlds, mode) for mode in MODES},
            "silence_deductions": silence_deductions(worlds)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("networks", type=Path, nargs="*")
    files = parser.parse_args().networks or [Path(__file__).with_name(k + ".json") for k in CASES]
    print(json.dumps({p.stem: audit(p) for p in files}, ensure_ascii=False, indent=2))
