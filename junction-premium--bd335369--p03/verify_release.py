"""Reproduce the experiment bundle and exercise both accepted and corrupted certificates."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiment import run
from supplements import bound_study, sensitivity
from v0 import probe
from verification import validate, verify_witness


def verify_release():
    evidence = Path(__file__).resolve().parent / "evidence"
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    if json.loads(json.dumps(probe())) != load(evidence/"v0.json"):
        raise AssertionError("V0 changed")
    if validate() != load(evidence/"verification.json"):
        raise AssertionError("V1 controls changed")
    with TemporaryDirectory() as tmp:
        output = Path(tmp)
        run(output)
        t = sensitivity(output/"ties")
        bound_study(output/"bounds")
        reproduced = sorted(p.relative_to(output) for p in output.rglob("*") if p.is_file())
        for p in reproduced:
            if (output/p).read_bytes() != (evidence/p).read_bytes():
                raise AssertionError(f"changed experiment artifact: {p}")
    if list(t["1"]["at_least_20"].values()) != [15,15,11] or t["1"]["changed_classification"] != [15,18,22,23]:
        raise AssertionError("changed paired threshold results")
    if list(t["2"]["at_least_20"].values()) != [1,1,1] or t["2"]["changed_classification"]:
        raise AssertionError("changed threshold results for delta=2")
    with (evidence/"bounds/bounds.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        k, h = int(row["k"]), int(row["spoke"])
        if row["mode"] == "strict":
            assert int(row["kmb"]) == (k-1)*(2*h-1)
        if row["mode"] == "distinct":
            assert int(row["kmb"]) == 2*h*(k-1)-91
        assert int(row["optimum"]) == k*h
    witnesses = ["max-ratio.json","max-premium.json","ties/seed15-first.json","ties/seed15-many.json",
                 "bounds/tie.json","bounds/strict.json","bounds/distinct.json"]
    for name in witnesses:
        verify_witness(load(evidence/name), True)
    damaged = load(evidence/"bounds/distinct.json")
    damaged["solution"]["kmb"]["edges"][0][2] += 1
    try:
        verify_witness(damaged)
    except ValueError:
        pass
    else:
        raise AssertionError("modified price accepted")
    return {"v0_reproduced": True, "v1_oracles_passed": True,
            "byte_identical_artifacts": len(reproduced), "paired_observations": 192,
            "bound_observations": len(rows), "witnesses_checked_with_oracle": len(witnesses),
            "corrupted_certificate_rejected": True}


if __name__ == "__main__":
    print(json.dumps(verify_release(), indent=2))
