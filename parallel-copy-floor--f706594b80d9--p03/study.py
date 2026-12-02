"""Enumerate finite functions in lexicographic order and retain raw rows."""
import csv
import itertools
import json
from collections import Counter
from pathlib import Path

from moves import greedy, scratch_count, snapshot, verify
from oracle import Oracle


def run_study(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fields = ("n", "goal", "kind", "changed", "snapshot_moves", "snapshot_slots",
              "greedy_moves", "greedy_slots", "bfs_moves", "bfs_slots", "gap",
              "zero_slot_moves")
    summary = []
    with (out / "cases.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(fields)
        for n in range(1, 5):
            one = Oracle(n)
            zero = Oracle(n, 0)
            gaps = Counter()
            kind_gaps = {"permutation": Counter(), "fanout": Counter()}
            totals = Counter()
            for goal in itertools.product(range(n), repeat=n):
                a, b = snapshot(goal), greedy(goal)
                c, z = one.witness(goal), zero.witness(goal)
                if c is None:
                    raise RuntimeError(f"one-slot oracle cannot reach {goal}")
                for seq in (a, b, c):
                    verify(goal, seq)
                if z is not None:
                    verify(goal, z)
                gap = len(b) - len(c)
                if gap < 0 or scratch_count(n, b) > 1:
                    raise RuntimeError(f"bounds violated for {goal}")
                changed = sum(d != s for d, s in enumerate(goal))
                kind = "permutation" if len(set(goal)) == n else "fanout"
                writer.writerow((n, " ".join(map(str, goal)), kind, changed, len(a),
                                 scratch_count(n, a), len(b), scratch_count(n, b),
                                 len(c), scratch_count(n, c), gap,
                                 "" if z is None else len(z)))
                gaps[gap] += 1
                kind_gaps[kind][gap] += 1
                totals.update(cases=1, snapshot=len(a), greedy=len(b), optimum=len(c),
                              reachable_without_scratch=int(z is not None))
            summary.append({"n": n, "totals": dict(totals), "gaps": dict(gaps),
                            "kind_gaps": {k: dict(v) for k, v in kind_gaps.items()},
                            "reachable_machine_states": {"one_slot": len(one.parents),
                                                         "zero_slot": len(zero.parents)}})
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
