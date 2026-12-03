"""Held-out, fixed-parameter robustness experiment for the two-wave comparison."""
import csv
from fractions import Fraction
import gzip
import io
import json
import random

from demography import compare, simulate

YEAR = 2013
BASE = 73
GAPS = [2, 3, 5, 9]
FRACTIONS = ["0.05", "0.175", "0.375"]
POSITIONS = [24, 41, 60]
SAMPLING = ["1", "0.65", "0.30"]
SEEDS = [127, 257, 389, 521, 653]
RAW_AGES = range(21, 65)
PARAMETERS = ["case", "mechanism", "truth", "gap", "fraction", "shock_first_age",
              "sampling", "seed"]


def worlds():
    for gap in GAPS:
        for fraction in FRACTIONS:
            yield "reporting", "age_locked", gap, fraction, None, False
            yield "matched_cohorts", "cohort_locked", gap, fraction, None, True
            for age in POSITIONS:
                yield "mixed", None, gap, fraction, age, False
        for age in POSITIONS:
            yield "single_cohort", "cohort_locked", gap, "0", age, False


def sample_wave(tables, probability, seed):
    # Separate waves have independent draws within each case. A shared seed pairs
    # alternative worlds and makes setting comparisons reproducible.
    rng = random.Random(seed)
    out = {}
    for year, counts in sorted(tables.items()):
        out[year] = {}
        for age in RAW_AGES:
            count = counts[age]
            out[year][age] = count if probability == 1 else sum(
                rng.random() < probability for _ in range(count))
    return out


def outcome_rows(cases):
    groups = {}
    for case in cases:
        known = bool(case["truth"])
        scope = "unique" if known else "mixed"
        strata = [("all", "all")] + [(key, str(case[key])) for key in
                 ("mechanism", "gap", "fraction", "shock_first_age", "sampling")]
        for dimension, value in strata:
            for method in ("residual", "first_whipple"):
                key = (scope, dimension, value, method)
                item = groups.setdefault(key, {"n": 0, "age_locked": 0, "cohort_locked": 0,
                                               "ambiguous": 0, "wrong": 0})
                item["n"] += 1
                pred = case[method]
                item[pred] += 1
                if known and pred not in ("ambiguous", case["truth"]):
                    item["wrong"] += 1
    rows = []
    for (scope, dimension, value, method), counts in sorted(groups.items()):
        called = counts["n"] - counts["ambiguous"]
        rows.append({"truth_scope": scope, "dimension": dimension, "value": value,
                     "method": method, **counts, "classified": called,
                     "coverage": called / counts["n"],
                     "wrong": counts["wrong"] if scope == "unique" else None,
                     "error_given_classified": counts["wrong"] / called
                     if scope == "unique" and called else None})
    return rows


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_grid(dest):
    manifest = {"design": "held-out parameter combinations, no threshold fitting",
                "year": YEAR, "base": BASE, "extra_per_shock": 3 * BASE,
                "gaps": GAPS, "reporting_fractions": FRACTIONS, "first_shock_ages": POSITIONS,
                "sampling_probabilities": SAMPLING, "sample_seeds": SEEDS,
                "raw_age_interval": [RAW_AGES.start, RAW_AGES.stop - 1],
                "replication": "one full census per setting; five paired seeds at each lower probability"}
    (dest / "design.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    cases = []
    # Fixed gzip metadata permits byte-for-byte verification on reruns.
    with (dest / "raw.csv.gz").open("wb") as stream, gzip.GzipFile(
            filename="", mode="wb", fileobj=stream, mtime=0) as compressed, io.TextIOWrapper(
                compressed, encoding="utf-8", newline="") as raw:
        writer = csv.writer(raw, lineterminator="\n")
        writer.writerow(["case", "year", "age", "true_count", "reported_count", "observed_count"])
        for mechanism, truth, gap, frac, age, matched in worlds():
            true, full = simulate(YEAR, gap, BASE, Fraction(frac),
                                  YEAR - age if age else None, 3 * BASE if age else 0, matched)
            for sampling in SAMPLING:
                for seed in ([0] if sampling == "1" else SEEDS):
                    data = sample_wave(full, float(sampling), seed)
                    summary = compare(data)[0]
                    name = f"{mechanism}-g{gap}-r{frac}-a{age or 0}-p{sampling}-s{seed}"
                    for year, counts in data.items():
                        writer.writerows([name, year, a, true[year][a], full[year][a], n]
                                         for a, n in counts.items())
                    fields = [name, mechanism, truth, gap, frac, age, sampling, seed]
                    row = dict(zip(PARAMETERS, fields))
                    w = summary["whipple"][str(YEAR)]["index"]
                    row.update(residual=summary["diagnosis"], reason=summary["reason"],
                               first_whipple="age_locked" if w is not None and w > 105 else "ambiguous",
                               whipple1=w, **summary["scores"], **summary["signal_rms"])
                    cases.append(row)
    write_rows(dest / "cases.csv", cases)
    groups = outcome_rows(cases)
    write_rows(dest / "rates.csv", groups)
    return [group for group in groups if group["dimension"] == "all"]
