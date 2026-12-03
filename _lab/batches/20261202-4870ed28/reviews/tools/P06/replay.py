"""Run with coverage.py installed. Pass the frozen project directory."""
import json
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile

import coverage

project = Path(sys.argv[1]).resolve()


def analyze(*args):
    cmd = [sys.executable, "-B", str(project / "run.py"), *map(str, args)]
    print("$", " ".join(cmd))
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(p.stdout, p.stderr, "exit", p.returncode)
    return p


def native(name, include_express):
    tracer = coverage.Coverage(config_file=False, include=["*/rates.py"], data_file=None)
    tracer.start()
    try:
        rates = runpy.run_path("rates.py")
        tracer.switch_context("keep")
        assert rates["rate"]("local") == 1
        if include_express:
            tracer.switch_context("drop")
            assert rates["rate"]("express") == 2
    finally:
        tracer.stop()
    tracer.json_report(show_contexts=True, outfile=name + ".json")
    record = json.loads(Path(name + ".json").read_text())["files"]["rates.py"]
    print("coverage", coverage.__version__, name, json.dumps(record, sort_keys=True))
    return record


with tempfile.TemporaryDirectory() as scratch:
    os.chdir(scratch)
    body = '\ndef rate(code):\n    if code == "local":\n        return 1\n    return 2\n'
    for leading_line in ["# Rates used by the shipping calculator.", '"""Shipping rates."""']:
        Path("rates.py").write_text(leading_line + "\n" + body)
        print("source", repr(Path("rates.py").read_text()))
        full, kept = native("all", True), native("kept", False)
        expected = set(kept["missing_lines"]) - set(full["missing_lines"])
        p = analyze("impact", "all.json", "--drop", "drop", "--json")
        if p.returncode == 0:
            got = {r["line"] for r in json.loads(p.stdout)["files"]["rates.py"]["lines"] if r["state"] == "lost"}
            assert got == expected == {6}
        print("native lost", sorted(expected), "analyzer rc", p.returncode)
    analyze("impact", project / "examples/reports/full.json", "--drop", "unknown-test")
    Path("bad.json").write_text("{")
    analyze("impact", "bad.json")
