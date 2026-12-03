"""Run from the frozen project's root. Reads only inputs, writes to a temporary directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], text=True).strip()

def load(path):
    return json.loads(path.read_text())

with tempfile.TemporaryDirectory() as scratch:
    work = Path(scratch)
    for case, gap, first, second in [
        ("vanished", 4, 41, -1), ("kept", 4, 41, 41), ("translated", 4, 41, 45),
        ("7-pairs", 33, 27, 60), ("8-pairs", 32, 27, 59)]:
        src = work / f"{case}.csv"
        with src.open("w", newline="") as stream:
            w = csv.writer(stream)
            w.writerow(["year","age","count"])
            for year, peak in [(1961, first),(1961+gap, second)]:
                for age in range(21,65):
                    w.writerow([year,age,120+400*(age==peak)])
        cli("echo.py","analyze",src,"--out",work/case)
        s = load(work/case/"summary.json")
        print(case, s["diagnosis"],s["reason"],len(s["score_first_ages"]),s["signal_rms"])
        if case in ("vanished","7-pairs"):
            assert s["diagnosis"]=="ambiguous"
        else:
            assert s["diagnosis"]==("age_locked" if case=="kept" else "cohort_locked")
    for a in (23,62):
        print("V1", cli("echo.py","analyze",f"reviews/repro-age{a}.csv","--out",work/str(a)))
        assert load(work/str(a)/"summary.json")["reason"]=="weak_first_wave_signal"
    cli("echo.py","grid","--out",work/"grid")
    for output in sorted((work/"grid").iterdir()):
        assert output.read_bytes()==(Path("evidence/v3/grid")/output.name).read_bytes()
    with (work/"grid/cases.csv").open() as stream:
        cases = list(csv.DictReader(stream))
    known = [r for r in cases if r["truth"] in ("age_locked","cohort_locked")]
    called = [r for r in known if r["residual"]!="ambiguous"]
    print("all/known/called/wrong",len(cases),len(known),len(called),sum(r["residual"]!=r["truth"] for r in called))
