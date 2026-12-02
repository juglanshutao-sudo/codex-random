"""Compare complete count-cost profiles with direct enumeration of whole-document cuts."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random
import re

from experiment import check_witness
from foundry import Policy, compose
from oracle import score_line


def exhaustive(text, policy):
    optional, forced = [], []
    for m in re.finditer(r"[^\r\n]*(?:\r\n|\n|$)", text):
        if m.start() == m.end():
            continue
        raw = m.group().rstrip("\r\n")
        for point in re.finditer(r" +|\u00ad", raw):
            a, b = point.span()
            if point.group() == "\u00ad":
                kind = "soft"
            elif a and b < len(raw) and "\u00a0" not in (raw[a-1], raw[b]):
                kind = "space"
            else:
                continue
            optional.append((m.start()+a, m.start()+b, kind))
        forced.append((m.start()+len(raw), m.end(), "hard" if m.group().endswith("\n") else "end"))
    if len(optional) > 14:
        raise ValueError("document exceeds enumeration limit")
    oracle = {}
    penalties = (policy.hyphen, policy.consecutive, policy.fitness_jump)
    for n in range(len(optional)+1):
        for cuts in combinations(optional, n):
            previous, start, total = None, 0, 0
            for end, after, kind in sorted([*cuts, *forced]):
                result = score_line(text[start:end], kind, policy.width, previous, penalties)
                if result is None:
                    break
                cost, fitness = result
                total += cost
                previous = None if kind == "hard" else fitness
                start = after
            else:
                count = n + len(forced)
                oracle[count] = min(oracle.get(count, total), total)
    return oracle


def verify(text, policy):
    expected = exhaustive(text, policy)
    report = compose(text, policy, frontier=True)
    actual = {row["lines"]: row["minimum_cost"] for row in report["frontier"]}
    assert actual == expected, (text, policy, actual, expected)
    for n, value in expected.items():
        layout = compose(text, policy, exact_lines=n)["exact"]
        assert layout["status"] == "ok" and layout["total_cost"] == value
        assert len(layout["lines"]) == n
        check_witness(text, policy, layout)
    impossible = max(expected, default=0) + 1
    rejected = compose(text, policy, exact_lines=impossible)["exact"]
    assert rejected["status"] == "infeasible"
    assert rejected["reason"] == ("line_count_unreachable" if expected else "width_infeasible")
    return expected


def run():
    rng = random.Random(1626)
    stats = Counter()
    for _ in range(220):
        n = rng.randint(1, 8)
        s = "x" * rng.randint(1, 4)
        for _ in range(1, n):
            s += rng.choice([" ", " ", "  ", "\u00ad", "\u00a0", "\r\n", "\n\n"]) + "x" * rng.randint(1, 4)
        policy = Policy(rng.randint(2, 14), rng.choice([0, 45]), rng.choice([0, 160]), rng.choice([0, 70]))
        profile = verify(s, policy)
        stats["documents"] += 1
        stats["width_infeasible"] += not profile
        stats["reachable_counts_checked"] += len(profile)
        stats["documents_with_multiple_counts"] += len(profile) > 1
        stats["documents_with_mandatory_breaks"] += "\n" in s
    sample = Path(__file__).with_name("examples") / "press-note.txt"
    report = compose(sample.read_bytes().decode(), Policy(18), exact_lines=13)
    return {"seed": 1626, "oracle_comparison": dict(stats), "press_note": {
        "width": 18, "unconstrained_lines": len(report["optimal"]["lines"]),
        "unconstrained_cost": report["optimal"]["total_cost"], "exact_lines": 13,
        "exact_cost": report["exact"]["total_cost"], "frontier": report["frontier"]}}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
