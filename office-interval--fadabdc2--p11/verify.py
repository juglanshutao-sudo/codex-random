"""Offline acceptance: independent numerical replay plus public CLI workflows."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from verify_diagnostics import validate

ROOT = Path(__file__).resolve().parent


def cli(*args, expect=0):
    command = [sys.executable, "-B", str(ROOT/"office.py"), *map(str, args)]
    proc = subprocess.run(command, capture_output=True, text=True)
    assert proc.returncode == expect, (proc.stdout, proc.stderr)
    return proc.stdout if expect == 0 else proc.stderr


def read(path):
    return json.loads(path.read_text())


def main():
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        run = temp/"first"
        cli("run", "--out", run)
        report = read(run/"report.json")
        stored = read(ROOT/"evidence/original/report.json")
        model = read(run/"model.json")
        assert report["periods"] == stored["periods"]
        assert report["all_sensors"] == stored["all_sensors"]
        assert report["light_rule"] == stored["light_rule"]
        assert sum(r["n"] for r in report["periods"].values()) == 20560
        assert hashlib.sha256((ROOT/"data/occupancy.zip").read_bytes()).hexdigest() == report["source_sha256"]
        assert sum(row["n"] for row in report["calibration_bins"]) == 9752
        assert cli("run", "--out", run, expect=1).startswith("office: choose")
        counts = [0]*4
        light = [0]*4
        squared_error = 0.
        dates = []
        with zipfile.ZipFile(ROOT/"data/occupancy.zip") as archive:
            reader = csv.reader(io.TextIOWrapper(archive.open("datatest2.txt")))
            next(reader)
            for _, date, *features, target in reader:
                raw = model["intercept"] + sum(
                    c*(float(v)-mean)/scale for v, c, mean, scale in
                    zip(features, model["coef"], model["mean"], model["scale"]))
                p = 1/(1+math.exp(-raw*model["slope"]-model["offset"]))
                truth = int(target)
                counts[2*truth + int(p >= 0.5)] += 1
                light[2*truth + int(float(features[2]) >= report["light_threshold_lux"])] += 1
                squared_error += (p-truth)**2
                dates.append(date)
        for name, values in [("all_sensors", counts), ("light_rule", light)]:
            assert values == [report[name][key] for key in ["tn", "fp", "fn", "tp"]]
        assert abs(report["all_brier"] - squared_error/len(dates)) < 1e-12
        with (run/"episodes.csv").open() as stream:
            ep = list(csv.DictReader(stream))
        assert len(ep) == report["episode_count"]
        assert sum(int(row["observations"]) for row in ep) == counts[1]+counts[2]
        longest = max(ep, key=lambda row: int(row["observations"]))
        assert longest["observations"] == "168"
        examples = ROOT/"examples/readings.csv"
        prediction_cmd = ["predict", "--model", run/"model.json", examples]
        output = [json.loads(line) for line in cli(*prediction_cmd).splitlines()]
        assert [p["occupied"] for p in output] == [1, 0]
        for row in output:
            z = row["base_log_odds"] + sum(row["log_odds_contributions"].values())
            assert abs(row["p_occupied"] - 1/(1+math.exp(-z))) < 1e-12
        # Reject malformed saved parameters before emitting the first prediction.
        forged = temp/"wrong-model.json"
        for change in ({"features": ["Light"]}, {"scale": [0]*5}, {"coef": [True]*5},
                       {"features": ["Light"]*5}, {"mean": ["1"]*5}, {"offset": float("nan")}):
            forged.write_text(json.dumps({**model, **change}))
            cmd = [sys.executable, "-B", str(ROOT/"office.py"), "predict", "--model", str(forged), str(examples)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            assert proc.returncode == 1 and not proc.stdout and "office:" in proc.stderr, change
        malformed = temp/"wide-feedback.csv"
        demo = (ROOT/"examples/demo-feedback.csv").read_text().rstrip()
        malformed.write_text(demo + ",unexpected\n")
        assert "field count" in cli("run", "--out", temp/"wide", "--feedback", malformed, expect=1)
        assert not (temp/"wide").exists()
        patched = temp/"patched"
        cli("run", "--out", patched, "--feedback", ROOT/"examples/demo-feedback.csv")
        alt = read(patched/"model.json")
        assert len(alt["feedback"]) == 1 and alt["coef"] != model["coef"]
        bad = temp/"bad.csv"
        for date, orig in [(dates[0], "1"), ("2015-02-09 00:00:00", "0"),
                           ("2015-02-02 14:19:00", "0")]:
            bad.write_text(f"date,original,replacement\n{date},{orig},{1-int(orig)}\n")
            assert "office:" in cli("run", "--out", temp/"rejected", "--feedback", bad, expect=1)
            assert not (temp/"rejected").exists()
        bad.write_text(examples.read_text().replace("21.76", "NaN"))
        assert "nonfinite" in cli("predict", "--model", run/"model.json", bad, expect=1)
        # Both narrow and wide corrections are refused before publishing the run.
        malformed.write_text("date,original,replacement\n2015-02-02 14:19:00,1\n")
        assert "field count" in cli("run", "--out", temp/"short", "--feedback", malformed, expect=1)
        assert not (temp/"short").exists()
        diag = temp/"diagnostics"
        cli("diagnose", "--out", diag)
        validate(ROOT, diag)
        validate(ROOT, ROOT/"evidence/diagnostics")
        print(f"PASS {len(dates)} independent row predictions; confusion {counts}; {len(ep)} episodes")
        print("PASS saved model explanations; real example; feedback refit; temporal and invalid-input guards")


if __name__ == "__main__":
    main()
