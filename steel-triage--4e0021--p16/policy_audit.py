"""Summarize subgroup outcomes of the frozen V1 held-out policy without fitting."""
import argparse
import csv
import hashlib
import io
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist

PREDICTIONS = Path(__file__).resolve().parent / "evidence/benchmark/test_predictions.csv"
SHA256 = "c36c8969443481e163649ec2b82b992f7cfc0bf1b39e39608a39666098fbe077"


def fraction(success, n):
    if not n:
        return dict(success=success, trials=n, rate=None, wilson95=None)
    p = success/n
    z = NormalDist().inv_cdf(.975)
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return dict(success=success, trials=n, rate=p,
                wilson95=[max(0.,center-half), min(1.,center+half)])


def summarize(rows):
    keep = [r for r in rows if r["accepted"] == "1"]
    correct = sum(r["true_label"] == r["model_label"] for r in keep)
    return {"rows":len(rows), "accepted":len(keep), "deferred":len(rows)-len(keep),
            "range_flagged":sum(r["in_training_range"] == "0" for r in rows),
            "accepted_errors":len(keep)-correct, "coverage":fraction(len(keep),len(rows)),
            "accepted_accuracy":fraction(correct,len(keep))}


def audit(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("held-out CSV differs from the frozen V1 predictions")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    labels = sorted({r["true_label"] for r in rows})
    groups = {axis:{label:summarize([r for r in rows if r[axis]==label]) for label in labels}
              for axis in ("true_label","model_label")}
    return dict(source_sha256=SHA256, overall=summarize(rows), groups=groups,
                method="Two-sided pointwise 95% Wilson score intervals, without continuity correction. Rows are treated as independent conditional on the frozen score policy. The split was stratified by true label; aggregate and prediction-conditioned intervals are descriptive binomial approximations. No multiplicity adjustment or threshold refit.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=PREDICTIONS)
    args=parser.parse_args()
    try:
        print(json.dumps(audit(args.predictions),indent=2))
    except (ValueError,OSError) as e:
        parser.exit(2,f"audit: {e}\n")
