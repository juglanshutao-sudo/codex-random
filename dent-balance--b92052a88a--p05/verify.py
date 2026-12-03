"""Re-run the saved examples plus an exhaustive small-loom check."""
import csv
import io
import json
import math
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
from dent import Reed, instructions, plan_reed

ROOT = Path(__file__).resolve().parent


def cli(*args, expected=0):
    result = subprocess.run([sys.executable, "dent.py", *map(str, args)], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == expected, (args, result.stdout, result.stderr)
    return result.stdout


def main():
    probe = subprocess.check_output([sys.executable, "v0/probe.py"], cwd=ROOT, text=True)
    assert probe == (ROOT / "evidence/v0.txt").read_text()
    for job, opts, filename in [
        ("studio-16", [], "studio-sheet.txt"),
        ("studio-16", ["--reed", "ten", "--format", "csv"], "ten.csv"),
        ("skip-8", ["--format", "json"], "skip-8.json"),
        ("metric-studio", ["--format", "json"], "metric.json"),
    ]:
        output = cli("examples/" + job + ".json", *opts)
        assert output == (ROOT / "evidence" / filename).read_text()
    raw = list(csv.DictReader((ROOT / "examples/source-facts.csv").read_text().splitlines()))
    rebuilt = []
    for example, source in [("studio-16", "Handwoven reader question"),
                            ("skip-8", "LoftyFiber skip-dent example")]:
        job = json.loads((ROOT / f"examples/{example}.json").read_text())
        rebuilt.extend((source, r["density"], job["target"]["value"]) for r in job["reeds"])
    assert rebuilt == [tuple(row.values()) for row in raw]
    ten = list(csv.DictReader(io.StringIO((ROOT / "evidence/ten.csv").read_text())))
    assert [r["load"] for r in ten].count("2") == 6
    assert ten[0]["dent"] == "46" and ten[-1]["last_end"] == "16"
    skip = json.loads((ROOT / "evidence/skip-8.json").read_text())
    assert [r["from_left"] for r in skip["sheet"] if r["load"] == 0] == [2, 5, 8, 11]
    assert all(r["first_end"] is None for r in skip["sheet"] if not r["load"])
    metric = json.loads((ROOT / "evidence/metric.json").read_text())
    assert (metric["selected"], metric["ranked"][0]["width_in"]) == ("studio-50", "700/127")
    assert metric["rejected"] == [{"reed": "sample", "capacity_ends": 104}]
    print("PASS published numeric cases, centered row addresses, skip rows, metric conversion and rejected reed")
    cases = 0
    for n in range(1, 18):
        for usable in range(1, 13):
            for cap in range(1, 4):
                for target in (Fraction(3, 2), Fraction(7), Fraction(10), Fraction(33, 2)):
                    reed = Reed("test", Fraction(10), usable, cap)
                    feasible = [d for d in range(1, usable + 1) if cap*d >= n]
                    result = plan_reed(n, target, reed)
                    cases += 1
                    if not feasible:
                        assert result is None
                        continue
                    want = min(feasible, key=lambda d: (abs(Fraction(10*n, d) - target),
                                                        d // math.gcd(n, d), d))
                    assert result.dents == want
                    sheet = list(instructions(n, result))
                    thread_ids = [i for row in sheet if row["load"]
                                  for i in range(row["first_end"], row["last_end"] + 1)]
                    assert thread_ids == list(range(1, n + 1))
                    assert all(0 <= row["load"] <= cap for row in sheet)
                    assert all(abs(2 * (row["ends_done"]*want - row["from_left"]*n)) <= want for row in sheet)
                    left, right = sheet[0]["dent"]-1, usable-sheet[-1]["dent"]
                    assert right - left in (0, 1)
    print(f"PASS {cases} exhaustive-reference comparisons and sleying invariants")
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        old = json.loads((ROOT / "examples/studio-16.json").read_text())
        job = base / "warp.json"
        dest = base / "result.txt"
        old["reeds"][0].pop("usable_dents")
        old["reeds"][0]["width"] = {"value": "25.55", "unit": "cm"}
        job.write_text(json.dumps(old))
        cli(job, "-o", dest)
        assert dest.read_text() == (ROOT / "evidence/studio-sheet.txt").read_text()
        cli(job, "--reed", "missing", expected=2)
        cli(job, "-o", job, expected=2)
        old["ends"] = 999
        job.write_text(json.dumps(old))
        assert json.loads(cli(job, "--format", "json", expected=3))["selected"] is None
        job.write_text('{"ends": 1,"ends": 2}')
        cli(job, expected=2)
    print("PASS width quantization, explicit selection, output round trip, invalid jobs and capacity failure")
    review = subprocess.check_output([sys.executable, "verify_v2.py"], cwd=ROOT, text=True)
    assert review == (ROOT / "evidence/review-v2.txt").read_text()
    print("PASS V1 reviewer challenges: no-solution recovery, display units, rounded near-tie")
    for name, targets, golden, fmt in [
        ("studio-16", ["8", "12", "16", "20"], "substitution-chart.txt", "text"),
        ("metric-studio", ["7.5", "8", "8.5"], "metric-chart.csv", "csv"),
    ]:
        job = "examples/" + name + ".json"
        assert cli(job, "--chart", *targets, "--format", fmt) == (ROOT / "evidence" / golden).read_text()
        rows = json.loads(cli(job, "--chart", *targets, "--format", "json"))["chart"]
        for t in targets:
            group = [r for r in rows if Fraction(r["target"]) == Fraction(t)]
            output = json.loads(cli(job, "--target", t, "--format", "json"))
            assert [r["reed"] for r in group if r["status"] != "unavailable"] == [p["reed"] for p in output["ranked"]]
            assert [r["reed"] for r in group if r["status"] == "unavailable"] == [p["reed"] for p in output["rejected"]]
            for row in group:
                if row["status"] == "unavailable":
                    continue
                sheet = json.loads(cli(job, "--target", t, "--reed", row["reed"], "--format", "json"))["sheet"]
                loads = [r["load"] for r in sheet]
                length = row["repeat_dents"]
                assert loads[:min(12, length)] == row["sley_first_12"]
                assert loads[:length] * row["repeat_count"] == loads
                width = Fraction(row["width"])
                assert sum(loads) / width == Fraction(row["achieved"])
    cli("examples/studio-16.json", "--chart", "8", "8.0", expected=2)
    cli("examples/studio-16.json", "--chart", "0", expected=2)
    cli("examples/studio-16.json", "--chart", "8", "--reed", "ten", expected=2)
    assert all(r["status"] == "unavailable" for r in json.loads(
        cli("examples/impossible.json", "--chart", "8", "--format", "json", expected=3))["chart"])
    print("PASS 7 chart targets × inventory matched independent single-target sheets, exact widths, repeat patterns and rejection diagnostics")


if __name__ == "__main__":
    main()
