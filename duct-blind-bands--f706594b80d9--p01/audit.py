"""Independently reaggregate the shipped run using only the standard library."""
import argparse
import csv
import gzip
from itertools import groupby
import json
import math
from pathlib import Path
from statistics import median


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit(path):
    cfg = json.loads((path / "config.json").read_text())
    common = ("layout","termination","errors","frequency_hz","method")
    def key(r):
        return tuple(r[k] for k in common)
    with (path / "frequencies.csv").open() as stream:
        summaries = {key(r):r for r in csv.DictReader(stream)}
    seen = set()
    seeds = set(range(cfg["first_seed"], cfg["first_seed"]+cfg["replicates"]))
    count = 0
    with gzip.open(path / "replicates.csv.gz","rt") as stream:
        for k, group in groupby(csv.DictReader(stream),key):
            check(k not in seen, f"Duplicated group {k}")
            seen.add(k)
            group = list(group)
            check(len(group) == len(seeds) and {int(r["seed"]) for r in group} == seeds, f"Seeds {k}")
            count += len(group)
            r0 = complex(*cfg["terminations"][k[1]])
            er, ea = [], []
            for r in group:
                if r["R_real"] == r["R_imag"] == "":
                    er.append(math.inf)
                    ea.append(math.inf)
                else:
                    value = complex(float(r["R_real"]),float(r["R_imag"]))
                    er.append(abs(value-r0))
                    ea.append(abs(abs(value)**2-abs(r0)**2))
            rank = math.ceil(.95*len(group))-1
            record = summaries[k]
            for name, expected in [("Rerr_median",median(er)),("Rerr_p95", sorted(er)[rank]),
                                   ("abs_alpha_err_p95",sorted(ea)[rank])]:
                check(math.isclose(float(record[name]),expected,rel_tol=5e-7,abs_tol=1e-8),
                      f"{name} {k}: {record[name]} vs {expected}")
            check(int(record["solved"]) == sum(map(math.isfinite,er)), f"Solved {k}")
            check(int(record["pass"]) == (sorted(er)[rank] < .05), f"Pass {k}")
    check(seen == summaries.keys(),"Mismatch between replicate and summary groups")
    with (path / "coverage.csv").open() as stream:
        coverage=list(csv.DictReader(stream))
    for r in coverage:
        rows=[s for s in summaries.values() if all(s[f]==r[f] for f in ("layout","termination","errors","method"))]
        passed=sum(int(s["pass"]) for s in rows)
        check(len(rows)==int(r["bins"]) and int(r["pass_bins"])==passed and
              math.isclose(passed/len(rows),float(r["fraction"])),f"Coverage {r}")
    grid=cfg["frequencies_hz"]
    expected_cases=len(cfg["layouts_m"])*len(cfg["terminations"])*3*3
    expected_freqs=(grid["last"]-grid["first"])//grid["step"]+1
    check(len(coverage)==expected_cases and len(seen)==expected_cases*expected_freqs,"Missing cases")
    print(f"Verified {count:,} per-seed records, {len(seen):,} frequency summaries, {len(coverage)} coverage groups.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,nargs="?",default=Path("results"))
    audit(parser.parse_args().directory)
