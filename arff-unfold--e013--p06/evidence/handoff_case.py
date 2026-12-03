"""Replay the V1 demo check and V2 verification on the same altered copy."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp)
    shutil.copytree(ROOT/"demo", stage/"demo")
    (stage/"evidence").mkdir()
    old_check = stage/"evidence/check_demo.py"
    shutil.copy(ROOT/"evidence/check_demo.py", old_check)
    package = stage/"demo/monitor"
    source = ROOT/"examples/monitor.arff"
    p = package/"data.csv"
    with p.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    rows[4][2] = "88"
    with p.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    before = p.read_bytes()
    print("Changed copy: data.csv record 4, attribute visits, 8 -> 88", flush=True)
    for args, expected in [([old_check], 0), ([ROOT/"verify.py", source, package], 2)]:
        run = subprocess.run([sys.executable,"-B",*map(str,args)], text=True, capture_output=True)
        print(f"{args[0].name} => exit {run.returncode}", (run.stdout+run.stderr).strip(), sep="\n")
        assert run.returncode == expected
    assert p.read_bytes() == before
