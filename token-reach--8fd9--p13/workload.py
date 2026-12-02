"""Measure a fully reversible bank of independent two-position stations."""

import argparse
import json
import platform
import sys
import time

from tokenreach.model import Net
from tokenreach.search import explore


def run(count):
    places = []
    initial = {}
    target = {}
    transitions = []
    for i in range(count):
        a, b = f"a{i}", f"b{i}"
        places.extend([a, b])
        initial[a] = 1
        target[b] = 1
        for p, q in [(a, b), (b, a)]:
            transitions.append({"id": f"{p}-{q}", "take": {p: 1}, "put": {q: 1}})
    model = {"places": places, "transitions": transitions, "initial": initial}
    start = time.perf_counter()
    result = explore(Net.load(model), target=target, max_states=2 ** count)
    elapsed = time.perf_counter() - start
    states, edges = len(result["nodes"]), len(result["edges"])
    shortest = len(result["target"]["witness"]["steps"])
    if (states, edges, shortest, result["complete"], result["deadlock"]["verdict"]) != (
            2 ** count, count * 2 ** count, count, True, "absent"):
        raise RuntimeError("状态图与独立工位的组合公式不符")
    return {"stations": count, "states": states, "labeled_edges": edges,
            "shortest_to_all_b": shortest, "seconds": round(elapsed, 4)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stations", nargs="*", type=int, default=[6, 9, 12], help="每组 1 至 14 个工位")
    args = parser.parse_args()
    if any(n < 1 or n > 14 for n in args.stations):
        parser.error("每组需要 1 至 14 个工位")
    print(json.dumps({"python": sys.version.split()[0], "platform": platform.platform(),
                      "runs": [run(n) for n in args.stations]}, indent=2))
