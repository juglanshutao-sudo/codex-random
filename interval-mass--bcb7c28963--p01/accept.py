"""Replay the protocol and verify published evidence (no network access)."""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path
import tempfile

from experiment import run

HERE = Path(__file__).resolve().parent


def check_close(new, original, location):
    for field in original:
        a, b = new[field], original[field]
        if isinstance(b, (str, bool)):
            assert a == b, (location, field, a, b)
        else:
            assert math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-8), (location, field, a, b)


def check_sensitivity(replay, evidence):
    from sensitivity import run as run_sensitivity
    run_sensitivity(replay)
    with (replay/"sensitivity-replicates.csv").open() as a, (evidence/"sensitivity-replicates.csv").open() as b:
        rows, refs = list(csv.DictReader(a)), list(csv.DictReader(b))
    assert len(rows) == len(refs) == 480
    for i, (row, ref) in enumerate(zip(rows, refs)):
        for field in row.keys() - {"law", "calendar", "converged"}:
            row[field], ref[field] = float(row[field]), float(ref[field])
        check_close(row, ref, i)
        assert math.isclose(row["early"]/4 + row["interior"]/2 + row["late"]/4,
                            row["difference"], abs_tol=1e-12)
        if row["calendar"] in ("synchronous", "five_early", "five_late"):
            assert row["planned_visits"] == 5
    by_calendar = {(r["law"], r["replicate"], r["calendar"]): r for r in rows}
    for r in rows:
        if r["calendar"] == "informative":
            paired = by_calendar[r["law"], r["replicate"], "permuted_informative"]
            assert r["planned_visits"] == paired["planned_visits"]
    for name, count in (("sensitivity-summary", 12), ("limited-refits", 2)):
        saved = json.loads((evidence/f"{name}.json").read_text())
        reproduced = json.loads((replay/f"{name}.json").read_text())
        assert len(saved) == len(reproduced) == count
        for row, ref in zip(reproduced, saved):
            if name == "limited-refits":
                assert (row["law"], row["replicate"]) == (ref["law"], ref["replicate"])
                assert row["slsqp_gap"] <= 1e-7 and row["em_gap"] > 1e-7
                assert 0 <= row["mean_loglik_gain"] <= row["em_gap"]
                assert row["max_grid_cdf_change"] < 1e-4
                assert abs(row["iae_change"] - ref["iae_change"]) < 1e-7
            else:
                check_close(row, ref, row["calendar"])
    print("Verified 480 sensitivity fits, 12 schedule/law groups, and 2 constrained refits.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sensitivity", action="store_true", help="also rerun the post hoc study (SciPy)")
    args = parser.parse_args()
    evidence = HERE / "results"
    with tempfile.TemporaryDirectory() as folder:
        replay = Path(folder)
        run(replay)
        with gzip.open(replay/"raw.csv.gz", "rb") as a, gzip.open(evidence/"raw.csv.gz", "rb") as b:
            assert a.read() == b.read(), "replayed observations differ"
        with gzip.open(replay/"raw.csv.gz", "rt") as stream:
            raw = list(csv.DictReader(stream))
        assert len(raw) == 40*96*2*3
        assert all(float(row["L"]) < float(row["T"]) <= float(row["R"]) for row in raw)
        with (replay/"replicates.csv").open() as a, (evidence/"replicates.csv").open() as b:
            ra, rb = list(csv.DictReader(a)), list(csv.DictReader(b))
        assert len(ra) == len(rb) == 240
        for i, (row, ref) in enumerate(zip(ra, rb)):
            for field in ("midpoint_iae", "turnbull_iae", "difference", "width", "gap"):
                row[field], ref[field] = float(row[field]), float(ref[field])
            check_close(row, ref, i)
        summary, ref_summary = [json.loads((p/"summary.json").read_text()) for p in (replay, evidence)]
        assert len(summary) == len(ref_summary) == 6
        for row, ref in zip(summary, ref_summary):
            check_close(row, ref, (row["law"], row["schedule"]))
        if args.sensitivity:
            check_sensitivity(replay, evidence)
        print(f"Verified {len(raw)} raw observations, {len(ra)} paired fits, {len(summary)} groups.")


if __name__ == "__main__":
    main()
