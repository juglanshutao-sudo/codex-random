"""Run independent comparisons and export all raw case rows to a new directory."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stages"))
from v0 import probability


def batch(requests):
    command = """const fs=require('fs'),{fit}=require('./model');
const jobs=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(jobs.map(j=>fit(j.counts,j.cap))));"""
    output = subprocess.run(["node", "-e", command], cwd=ROOT, check=True,
                            input=json.dumps(requests), text=True, capture_output=True)
    return json.loads(output.stdout)


def verify(out):
    out.mkdir(parents=True, exist_ok=True)
    cases = json.loads((ROOT / "experiments/cases.json").read_text())
    results = dict(zip([c["id"] for c in cases], batch(cases)))
    jobs = [{"counts": row, "cap": 16} for row in itertools.product(range(4), repeat=3)]
    points = 0
    error = 0
    for result in batch(jobs):
        for row in result["profile"]:
            error = max(error, abs(math.exp(row["logLikelihood"]) -
                        probability(result["counts"], row["n"])))
            points += 1
    assert error < 1e-10, error
    ext = results["field_reference"]
    assert abs(ext["best"]["n"] - 237.5965440) < 1
    assert abs(ext["best"]["p"] - .3223336) < .002
    assert ext["ranges"] == [[195,370]]
    full = results["first_pass_only"]["best"]
    assert (full["n"],full["p"],full["logLikelihood"]) == (7,1,0)
    assert results["no_catch"]["best"] is None
    assert results["no_catch"]["ranges"] == [[0,25]]
    assert all(row["logLikelihood"] == 0 for row in results["no_catch"]["profile"])
    for key in ("rising25", "rising100", "rising800", "reversed"):
        assert results[key]["status"] == "peak-at-cap"
    assert results["declining"]["ranges"] == [[20,35]]
    invalids = [("[1]", "10"), ("[1,-2]", "10"), ("[1.2,2]", "10"),
                ("[3,4]", "6"), ("[0,0]", "50001"), ("[2,0]", "4.5")]
    for counts, cap in invalids:
        run = subprocess.run(["node", "cli.js", counts, cap],cwd=ROOT,capture_output=True)
        assert run.returncode == 2
    with (out/"profile.csv").open("w",newline="") as file:
        writer=csv.writer(file)
        writer.writerow(["case","N","detection","log_likelihood","deviance"])
        for name, result in results.items():
            for row in result["profile"]:
                writer.writerow([name,row["n"],row["p"],row["logLikelihood"],row["deviance"]])
    summary = {k: {f:r[f] for f in ("counts","cap","best","ranges","status")} for k,r in results.items()}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"{len(cases)} cases; {points} independent likelihood checks; max absolute error {error:.3g}; {len(invalids)} invalid inputs rejected.")
    print("External FSA reference:",ext["best"],"support",ext["ranges"])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    verify(parser.parse_args().out)
