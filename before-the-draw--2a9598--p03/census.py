"""Finite census under a uniform distribution of named strict preference profiles."""
import argparse
from contextlib import ExitStack
import csv
import json
from collections import Counter
from itertools import permutations, product
from math import factorial
from pathlib import Path

from mechanism import compare_assignments, cycle_certificate, eating, envy, exchange, random_priority, validate


def signature(values):
    return "+".join(map(str, sorted(Counter(values).values(), reverse=True)))


def census(n, directory):
    directory.mkdir(parents=True, exist_ok=True)
    orders = list(permutations(range(n)))
    groups = {}
    fields = ("profiles", "rsd_cycle", "rsd_envy_failure", "different_matrices", "ps_cycle", "ps_envy_failure")
    relations = ("equal", "ps_dominates", "rsd_dominates", "incomparable")
    cross = {state: dict.fromkeys(relations, 0) for state in ("no_cycle", "cycle")}
    with ExitStack() as files:
        raw = files.enter_context((directory / "profiles.csv").open("w", newline="", encoding="utf-8"))
        audit = files.enter_context((directory / "comparison.csv").open("w", newline="", encoding="utf-8"))
        comparisons = csv.writer(audit, lineterminator="\n")
        comparisons.writerow(("rankings", "rsd_cycle", "relation", "positive_cutoffs", "negative_cutoffs", "ps_minus_rsd"))
        writer = csv.writer(raw, lineterminator="\n")
        writer.writerow(("rankings", "first_choice_counts", "identical_rank_counts") + fields[1:])
        for suffix in product(orders, repeat=n-1):
            profile = (orders[0],) + suffix
            rsd = random_priority(profile)
            ps, _ = eating(profile)
            validate(rsd)
            validate(ps)
            cycle = cycle_certificate(profile, rsd)
            if cycle:
                exchange(profile, rsd, cycle)
            flags = tuple(map(int, (bool(cycle), bool(envy(profile, rsd)), rsd != ps,
                                    bool(cycle_certificate(profile, ps)), bool(envy(profile, ps)))))
            first = signature(row[0] for row in profile)
            full = signature(profile)
            for group in ("all", "first=" + first, "full=" + full, f"first={first}/full={full}"):
                groups.setdefault(group, Counter()).update(dict(zip(fields, (1,) + flags)))
            rows = " ".join("".join(chr(65+x) for x in row) for row in profile)
            writer.writerow((rows, first, full) + flags)
            relation, differences = compare_assignments(profile, ps, rsd)
            positive = sum(x > 0 for row in differences for x in row)
            negative = sum(x < 0 for row in differences for x in row)
            cross["cycle" if cycle else "no_cycle"][relation] += 1
            deltas = "|".join(" ".join(map(str, row)) for row in differences)
            comparisons.writerow((rows, int(bool(cycle)), relation, positive, negative, deltas))
    summary = {"n": n, "weight_per_row": factorial(n), "named_profiles": factorial(n)**n,
               "groups": dict(sorted(groups.items()))}
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (directory / "cross.json").write_text(json.dumps(cross, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="等权代表穷举；--out 为保存逐份记录及分层统计的目录。")
    parser.add_argument("-n", choices=(2, 3, 4), type=int, default=4)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = census(args.n, args.out)
    print(json.dumps(result["groups"]["all"], indent=2))
