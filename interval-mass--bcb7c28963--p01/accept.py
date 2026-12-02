"""Replay the protocol and verify published evidence (no network access)."""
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


def main():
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
        print(f"Verified {len(raw)} raw observations, {len(ra)} paired fits, {len(summary)} groups.")


if __name__ == "__main__":
    main()
