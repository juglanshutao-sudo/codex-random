"""Audit finite-grid coverage and nearest-rank errors independently, using the standard library."""
import argparse
import csv
import gzip
from itertools import combinations, groupby, product
import json
import math
from pathlib import Path
from statistics import median


GROUP = ("layout", "termination", "errors", "method")
METRICS = ("Rerr_median", "Rerr_p95", "abs_alpha_err_p95")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def matches(actual, expected):
    # The compressed CSV stores estimates with ten significant digits.
    return math.isclose(float(actual), expected, rel_tol=5e-7, abs_tol=1e-8)


def geometry(x, k, method):
    pairs = tuple(combinations(range(3), 2))
    scores = [abs(math.sin(k * (x[b] - x[a]))) for a, b in pairs]
    if method == "fixed":
        scores = scores[:1]
    elif method == "best_pair":
        scores = [max(scores)]
    n = 3 if method == "least_squares" else 2
    # Gram determinant = 4 sum sin²(k Δx); avoids cancellation near zero.
    determinant = 4 * sum(s*s for s in scores)
    larger = n + math.sqrt(max(0, n*n-determinant))
    ratio = math.sqrt(determinant) / larger
    singular = ratio <= 1e-12
    return "singular" if singular else ("ill" if ratio <= .1 else "ok")


def group_key(row):
    return tuple(row[name] for name in GROUP)


def frequency_key(row):
    return (*group_key(row), int(row["frequency_hz"]))


def unique_rows(path, key, expected):
    with path.open() as f:
        rows = {}
        for row in csv.DictReader(f):
            k = key(row)
            check(k not in rows, f"{path.name}: duplicate {k}")
            rows[k] = row
    check(rows.keys() == expected, f"{path.name}: unexpected or missing keys")
    return rows


def audit(path):
    cfg = json.loads((path / "config.json").read_text())
    grid = cfg["frequencies_hz"]
    frequencies = range(grid["first"], grid["last"]+1, grid["step"])
    groups = set(product(cfg["layouts_m"], cfg["terminations"], ("noise", "bias", "combined"),
                         ("fixed", "best_pair", "least_squares")))
    expected = {(*g, f) for g in groups for f in frequencies}
    summaries = unique_rows(path / "frequencies.csv", frequency_key, expected)
    coverage = unique_rows(path / "coverage.csv", group_key, groups)
    checked = set()
    seeds = set(range(cfg["first_seed"], cfg["first_seed"]+cfg["replicates"]))
    count = 0
    stats = {g: [] for g in groups}
    with gzip.open(path / "replicates.csv.gz", "rt") as stream:
        for key, group in groupby(csv.DictReader(stream), frequency_key):
            check(key in expected and key not in checked, f"Unexpected group {key}")
            checked.add(key)
            rows = list(group)
            check(len(rows) == len(seeds) and {int(r["seed"]) for r in rows} == seeds, f"Seeds {key}")
            count += len(rows)
            layout, term, _, method, f = key
            truth = complex(*cfg["terminations"][term])
            er, ea = [], []
            for r in rows:
                if r["R_real"] == r["R_imag"] == "":
                    er.append(math.inf)
                    ea.append(math.inf)
                else:
                    value = complex(float(r["R_real"]), float(r["R_imag"]))
                    check(math.isfinite(abs(value)), f"Nonfinite complex result {key}")
                    er.append(abs(value-truth))
                    ea.append(abs(abs(value)**2-abs(truth)**2))
            rank = math.ceil(.95*len(rows))-1
            tail = sorted(er)[rank]
            record = summaries[key]
            for name, value in zip(METRICS, (median(er), tail, sorted(ea)[rank])):
                check(matches(record[name], value), f"{name}: {key}")
            x = cfg["layouts_m"][layout]
            k = 2*math.pi*f/cfg["sound_speed_m_s"]
            singularity = geometry(x, k, method)
            fixed_sine = abs(math.sin(k*(x[1]-x[0])))
            near = geometry(x, k, "fixed") != "singular" and fixed_sine < .15
            check(record["geometry"] == singularity and matches(record["fixed_sine"], fixed_sine),
                  f"Geometry {key}")
            check(int(record["solved"]) == sum(map(math.isfinite, er)) and int(record["total"]) == len(seeds),
                  f"Solved {key}")
            check(int(record["pass"]) == (tail < .05), f"Pass {key}")
            stats[key[:-1]].append((tail, near, singularity == "singular"))
    check(checked == expected, "Missing replicate groups")
    for key, rows in stats.items():
        record = coverage[key]
        passed = sum(tail < .05 for tail, _, _ in rows)
        near = [tail for tail, is_near, _ in rows if is_near]
        check(len(rows) == int(record["bins"]) and passed == int(record["pass_bins"])
              and matches(record["fraction"], passed/len(rows)), f"Coverage {key}")
        check(len(near) == int(record["near_fixed_bins"]), f"near_fixed_bins: {key}")
        check(sum(s for _, _, s in rows) == int(record["singular_bins"]), f"singular_bins: {key}")
        check(matches(record["near_fixed_median_of_p95"], median(near)) if near
              else record["near_fixed_median_of_p95"] == "", f"near_fixed_median_of_p95: {key}")
    print(f"Verified {count:,} per-seed records, {len(checked):,} frequency summaries, "
          f"{len(coverage)} coverage groups including near-null and singular metrics.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("results"))
    audit(parser.parse_args().directory)
