"""Minimal transport experiment before the full event engine."""
from itertools import permutations
import json


def exercise(order):
    # Two incarnations of the same logical quote, with the old one revoked.
    mail = {"old+": (1, 1, 10), "old-": (1, -1, 10), "new+": (2, 1, 17)}
    balance = {}
    observations = []
    for name in order:
        incarnation, sign, value = mail[name]
        count, _ = balance.get(incarnation, (0, value))
        balance[incarnation] = (count + sign, value)
        observations.append(sum(v for n, v in balance.values() if n == 1))
    assert observations[-1] == 17
    return {"arrival": list(order), "visible_sums": observations}


if __name__ == "__main__":
    trials = [exercise(p) for p in permutations(["old+", "old-", "new+"])]
    histories = [2, 5, 6]
    transit = [3]
    frontier = min(transit, default=float("inf"))
    committed = [t for t in histories if t < frontier]
    assert committed == [2]
    print(json.dumps({"transport": trials, "network_timestamps": transit,
                      "commit_before": frontier, "fossils": committed}, indent=2))
