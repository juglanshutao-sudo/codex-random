"""Reproduce CLI outcomes, certificate sizes and binding for a growing braid."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, expected_code):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "braid.py"), *args],
                            capture_output=True, text=True)
    if result.returncode != expected_code:
        raise RuntimeError(f"expected {expected_code}, got {result.returncode}: {result.stderr}")
    return result


print("Python", sys.version.split()[0])
with tempfile.TemporaryDirectory() as td:
    for repeats in (4, 10, 32):
        word = " ".join(["1 -2"] * repeats)
        base = ["compare", "--json", "--strands=3", "--left=" + word, "--right="]
        print(f"left=(1 -2)^{repeats}, right=empty")
        for compact in (False, True):
            cert = Path(td) / "current.json"
            limit = 100000
            extras = ["--compact"] if compact else []
            expected = 3 if repeats == 32 and not compact else 0
            result = run([*base, *extras, "--certificate", str(cert), f"--max-letters={limit}"], expected)
            label = "S7-first" if compact else "exact"
            if expected == 3:
                print(f"  {label} / exit 3 / {result.stderr.strip()}")
                continue
            report = json.loads(result.stdout)
            witness = report["witness"]
            if report["equivalent"] or json.loads(cert.read_text()) != witness:
                raise RuntimeError("comparison result and saved witness disagree")
            checked = run(["verify", str(cert), "--expect-strands=3",
                           "--expect-left=" + word, "--expect-right="], 0)
            print(f"  {label} / exit 0 / {witness['schema']} / {cert.stat().st_size} bytes"
                  f" / {checked.stdout.splitlines()[0]}")
