"""Exhaust two-profile three-constraint contrasts; then check up to seven columns."""
import itertools
import json
import random

from prediction import predict
from ranking import Candidate
from tableau import Table


def pair(signs):
    return [tuple(max(i,0) for i in signs), tuple(max(-i,0) for i in signs)]


def table(width, groups, labelled):
    return Table([f"C{i+1}" for i in range(width)],
                 {f"g{g}":[Candidate(n+2, f"c{n}", tuple(counts), labelled and n == 0)
                           for n, counts in enumerate(profiles)]
                  for g, profiles in enumerate(groups)})


def main():
    stats = {"exhaustive_tables": 0, "seeded_tables": 0, "infeasible_training_tables":0,
             "feasible_candidate_witnesses_checked":0, "candidate_decisions_checked":0,
             "compatible_total_orders_scored":0}
    def check(width, training, query):
        report = predict(table(width, training, True), table(width, query, False), check=True)
        stats["infeasible_training_tables"] += int(report["status"] == "training-conflict")
        stats["compatible_total_orders_scored"] += report["oracle"]["admissible_orders"]
        for records in report["inputs"].values():
            stats["candidate_decisions_checked"] += len(records)
            stats["feasible_candidate_witnesses_checked"] += sum(row["possible"] for row in records)

    contrasts = list(itertools.product([-1,0,1], repeat=3))
    for obs, forecast in itertools.product(contrasts, repeat=2):
        check(3, [pair(obs)], [pair(forecast)])
        stats["exhaustive_tables"] += 1
    seed = 903
    rng = random.Random(seed)
    for width in range(1,8):
        def profiles(n):
            return [tuple(rng.randrange(4) for _ in range(width)) for _ in range(n)]
        for _ in range(16):
            check(width, [profiles(rng.randint(1,4)) for _ in range(rng.randint(1,3))],
                  [profiles(rng.randint(1,5)) for _ in range(rng.randint(1,3))])
            stats["seeded_tables"] += 1
    print(json.dumps({"seed": seed, **stats}, indent=2))


if __name__ == "__main__":
    main()
