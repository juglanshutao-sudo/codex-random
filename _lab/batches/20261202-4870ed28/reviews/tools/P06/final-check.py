"""Record independent capture, pin, source-aware analysis and retained run."""
import coverage
import json
from pathlib import Path
import runpy
import os
import sys
import subprocess
import tempfile

project = Path(sys.argv[1]).resolve()
print("interpreter", sys.implementation.name, sys.version, "coverage", coverage.__version__, coverage.__file__)
def run(*args, expected=0):
    cmd = [sys.executable, "-B", str(project / "run.py"), *map(str, args)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    print("$", *cmd, "rc", p.returncode, p.stderr)
    if p.stdout: print(p.stdout)
    assert p.returncode == expected
    return p.stdout

def capture(name, options):
    c = coverage.Coverage(config_file=False, include=["*/fees.py"], data_file=None)
    c.start()
    try:
        cost = runpy.run_path("fees.py")["cost"]
        for option in options:
            c.switch_context(option)
            cost(option)
    finally:
        c.stop()
    c.json_report(outfile=name, show_contexts=True)
    record = json.loads(Path(name).read_bytes()); print("coverage raw", name, json.dumps(record["files"], sort_keys=True))
    return record["files"]["fees.py"]

with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    src = Path("fees.py")
    src.write_text('"""A fee schedule.\nFor current contracts.\n"""\ndef cost(code):\n    base = (\n        2 if code == "keep"\n        else 3\n    )\n    if code == "drop":\n        return base + 5\n    return base\n')
    Path("unmeasured.py").write_text("def future():\n    return 9\n")
    all_ = capture("both.json", ["keep", "drop"])
    kept = capture("kept.json", ["keep"])
    run("pin", "both.json", "--source-root", ".", "-o", "lock")
    cmd = ["impact", "both.json", "--drop", "drop", "--source-root", ".", "--source-lock", "lock", "--json"]
    impact = json.loads(run(*cmd))
    assert set(impact["files"]) == {"fees.py"}
    rows = impact["files"]["fees.py"]["lines"]
    lost = {r["line"] for r in rows if r["state"] == "lost"}
    assert lost == set(kept["missing_lines"]) - set(all_["missing_lines"]) == {10}
    print("compared retained missing/lost", sorted(lost), "unmeasured.py absent")
    src.write_text(src.read_text().replace("base + 5", "base + 8"))
    run(*cmd, expected=2)
