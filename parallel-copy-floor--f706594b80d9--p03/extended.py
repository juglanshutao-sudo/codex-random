"""Audit the structural bound and representative scheduler against integer BFS."""
import csv
import gzip
import io
import itertools
import json
from collections import Counter
from pathlib import Path

from moves import greedy, scratch_count, snapshot, verify
from packed_oracle import shortest_lengths
from representatives import schedule
from structure import cycle_bound


def run_extended(out, maximum=6):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    # Zero timestamp and empty original filename make the gzip header portable.
    with (out / "extended-cases.csv.gz").open("wb") as raw, \
         gzip.GzipFile(fileobj=raw, filename="", mtime=0, mode="wb") as compressed, \
         io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("n", "goal", "changed", "pure_cycles", "graph_bound", "bfs_one_slot",
                         "representative_moves", "representative_slots", "greedy_moves",
                         "greedy_slots", "snapshot_moves", "snapshot_slots", "greedy_gap"))
        for n in range(1, maximum + 1):
            lengths, states = shortest_lengths(n)
            gaps = Counter()
            costs = Counter()
            for goal in itertools.product(range(n), repeat=n):
                changed, pure = cycle_bound(goal)
                optimum = lengths[goal]
                reused, simple, baseline = schedule(goal), greedy(goal), snapshot(goal)
                for moves in (reused, simple, baseline):
                    verify(goal, moves)
                bound = changed + len(pure)
                gap = len(simple) - optimum
                if (optimum != len(reused) or optimum != bound or gap < 0
                        or scratch_count(n, reused) > 1 or scratch_count(n, simple) > 1):
                    raise RuntimeError(f"disagreement at {goal}")
                writer.writerow((n, " ".join(map(str, goal)), changed, len(pure), bound, optimum,
                                 len(reused), scratch_count(n, reused), len(simple),
                                 scratch_count(n, simple), len(baseline), scratch_count(n, baseline), gap))
                gaps[gap] += 1
                costs.update(snapshot=len(baseline), greedy=len(simple), representative=len(reused),
                             bfs=optimum, graph_bound=bound)
            summary.append({"n": n, "cases": n ** n, "reachable_machine_states": states,
                            "verified_schedules": 3 * n ** n, "greedy_gap_counts": dict(sorted(gaps.items())),
                            "move_totals": dict(costs), "representative_bfs_disagreements": 0,
                            "graph_bfs_disagreements": 0})
    (out / "extended-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
