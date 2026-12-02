"""Finite census under a uniform distribution of named strict preference profiles."""
import argparse
import csv
import json
from collections import Counter
from itertools import permutations, product
from math import factorial
from pathlib import Path

from mechanism import cycle_certificate, eating, envy, exchange, random_priority, validate


def signature(values):
    return "+".join(map(str, sorted(Counter(values).values(), reverse=True)))


def census(n, directory):
    directory.mkdir(parents=True, exist_ok=True)
    orders = list(permutations(range(n)))
    groups = {}
    fields = ("profiles", "rsd_cycle", "rsd_envy_failure", "different_matrices", "ps_cycle", "ps_envy_failure")
    with (directory / "profiles.csv").open("w", newline="", encoding="utf-8") as raw:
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
    summary = {"n": n, "weight_per_row": factorial(n), "named_profiles": factorial(n)**n,
               "groups": dict(sorted(groups.items()))}
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="等权代表穷举；--out 为保存逐份记录及分层统计的目录。")
    parser.add_argument("-n", choices=(2, 3, 4), type=int, default=4)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = census(args.n, args.out)
    print(json.dumps(result["groups"]["all"], indent=2))
