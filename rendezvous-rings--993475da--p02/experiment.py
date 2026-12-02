#!/usr/bin/env python3
"""Replay the same keys, workloads and node sets through three placement rules."""
import argparse
from bisect import bisect_left
import csv
from fractions import Fraction
from hashlib import blake2b
import json
from pathlib import Path
from struct import Struct

from capacity import capacity_interval

ENCODE = Struct(">QQQ")
STUDY = Path(__file__).parent / "configs" / "study.json"


def digest(domain, seed, first, second=0):
    data = domain + ENCODE.pack(seed, first, second)
    return int.from_bytes(blake2b(data, digest_size=8).digest(), "big")


class Placement:
    """Integer identities survive node removal. Smaller IDs win exact ties."""
    def __init__(self, method, members, vnodes, seed):
        self.members = tuple(sorted(members))
        if not self.members or len(set(self.members)) != len(self.members):
            raise ValueError("membership must contain distinct nonempty node IDs")
        if method not in ("ring", "modulo", "hrw"):
            raise ValueError(f"unknown method {method}")
        self.method = method
        self.seed = seed
        self.tokens = []
        if method == "ring":
            if vnodes < 1:
                raise ValueError("ring needs at least one token per node")
            self.tokens = sorted((digest(b"T", seed, node, replica), node)
                                 for node in self.members for replica in range(vnodes))
        self.positions = [point for point, _ in self.tokens]

    def owner(self, key):
        if self.method == "hrw":
            return max(self.members, key=lambda node: digest(b"H", self.seed, key, node))
        point = digest(b"K", self.seed, key)
        if self.method == "ring":
            i = bisect_left(self.positions, point)
            return self.tokens[i % len(self.tokens)][1]
        return self.members[point % len(self.members)]


def weights_for(keys, hot_share):
    """One hot key and equally popular remaining keys, using exact integer units."""
    a, b = hot_share.numerator, hot_share.denominator
    return [a * (keys - 1)] + [b - a] * (keys - 1)


def evaluate(owners, old, members, survivors, weights):
    counts = {node: [0, 0] for node in members}
    moved_keys = moved_units = survivor_moves = 0
    for k, (owner, units) in enumerate(zip(owners, weights, strict=True)):
        counts[owner][0] += 1
        counts[owner][1] += units
        if old is not None and old[k] != owner:
            moved_keys += 1
            moved_units += units
            survivor_moves += int(old[k] in survivors and owner in survivors)
    n, k, total = len(members), len(owners), sum(weights)
    loads = list(counts.values())
    peak_keys = max(c for c, _ in loads)
    peak_units = max(w for _, w in loads)
    metrics = {
        "peak_keys": peak_keys,
        "peak_units": peak_units,
        "key_peak": n * peak_keys / k,
        "demand_peak": n * peak_units / total,
        "key_cv2": n * sum(c*c for c, _ in loads) / (k*k) - 1,
        "moved_keys": moved_keys if old is not None else "",
        "moved_units": moved_units if old is not None else "",
        "survivor_moves": survivor_moves if old is not None else "",
        "total_units": total,
    }
    return metrics, loads


def positive_integer(value, minimum):
    return type(value) is int and minimum <= value < 2**64


def validate(cfg):
    required = {"seeds", "virtual_nodes", "cases"}
    if not isinstance(cfg, dict) or not required <= cfg.keys() <= required | {"headroom"}:
        raise ValueError("expected seeds, virtual_nodes, cases and optional headroom")
    headroom = cfg.get("headroom", "3/2")
    if not isinstance(headroom, str) or Fraction(headroom) <= 0:
        raise ValueError("headroom must be a quoted positive rational number")
    for field, minimum in (("seeds", 0), ("virtual_nodes", 1)):
        arr = cfg[field]
        if (not isinstance(arr, list) or not arr or
                any(not positive_integer(x, minimum) for x in arr) or len(set(arr)) != len(arr)):
            raise ValueError(f"{field} must contain distinct integers at least {minimum}")
    cases = cfg["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a nonempty list")
    names = set()
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"name", "nodes", "keys", "hot_share"}:
            raise ValueError("each case needs name, nodes, keys and hot_share")
        name = case["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("case names must be nonempty and distinct")
        names.add(name)
        if any(not positive_integer(case[field], 2) for field in ("nodes", "keys")):
            raise ValueError("cases require at least two nodes and two keys")
        if not isinstance(case["hot_share"], str):
            raise ValueError("hot_share must be a quoted rational number")
        p = Fraction(case["hot_share"])
        if not Fraction(1, case["keys"]) <= p <= 1:
            raise ValueError("hot_share must lie between 1 / keys and 1")


def replay(cfg):
    validate(cfg)
    observations, per_node = [], []
    headroom = Fraction(cfg.get("headroom", "3/2"))
    methods = [("modulo", 0), ("hrw", 0)] + [("ring", v) for v in cfg["virtual_nodes"]]
    for case in cfg["cases"]:
        n, k = case["nodes"], case["keys"]
        base = tuple(range(n))
        events = [("base", base), ("join", (*base, n)), ("leave", tuple(i for i in base if i != n // 2))]
        weights = weights_for(k, Fraction(case["hot_share"]))
        for seed in cfg["seeds"]:
            for method, vnodes in methods:
                initial = None
                for event, members in events:
                    placement = Placement(method, members, vnodes, seed)
                    owners = [placement.owner(i) for i in range(k)]
                    metrics, loads = evaluate(owners, initial, members, set(base) & set(members), weights)
                    interval = capacity_interval([count for count, _ in loads], members.index(owners[0]), headroom)
                    metrics.update(headroom=str(headroom), capacity_feasible=int(interval is not None),
                                   hot_share_min=str(interval[0]) if interval else "",
                                   hot_share_max=str(interval[1]) if interval else "")
                    fields = dict(case=case["name"], seed=seed, method=method, vnodes=vnodes, event=event)
                    observations.append(dict(fields, nodes=len(members), keys=k, hot_share=case["hot_share"],
                                             token_entries=len(placement.tokens), hashes_per_lookup=(
                                                 len(members) if method == "hrw" else 1), **metrics))
                    for node, (count, units) in zip(members, loads, strict=True):
                        per_node.append(dict(fields, node=node, keys=count, units=units, hot_owner=int(node == owners[0])))
                    if event == "base":
                        initial = owners
    return observations, per_node


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    from report import report
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=STUDY, help="JSON experiment plan")
    parser.add_argument("--out", type=Path, required=True, help="result directory")
    args = parser.parse_args()
    try:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        observations, per_node = replay(cfg)
        summary = report(cfg, observations)
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out / "observations.csv", observations)
        write_csv(args.out / "nodes.csv", per_node)
        (args.out / "config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        (args.out / "report.md").write_text(summary, encoding="utf-8")
    except (ValueError, ZeroDivisionError, OSError) as err:
        parser.exit(2, f"experiment failed: {err}\n")
    print(f"{len(observations)} observations, {len(per_node)} node rows → {args.out}")


if __name__ == "__main__":
    main()
