"""Reproduce the documented sequence in an isolated directory using fresh processes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    db = Path(work) / "desk.sqlite"
    def cli(cmd, *args):
        proc = subprocess.run([sys.executable, str(ROOT / "cultivar.py"), cmd, str(db), *map(str, args)],
                              check=True, capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        return proc.stdout.strip()
    cli("train")
    batch = cli("predict", ROOT / "examples/inbox.csv", "--source", "UCI Wine classroom replay: rows 15, 84, 162 (zero-based)")
    first = json.loads(cli("show", batch, "--sample", "wine-162"))["samples"][0]
    assert first["prediction"]["set"] == [] and first["decision"] == "unreviewed"
    cli("review", batch, "wine-162", "defer", "--reviewer", "classroom-demo", "--note", "Empty set; consult the source label.")
    cli("review", batch, "wine-162", "class_2", "--reviewer", "classroom-demo",
        "--note", "Revealed UCI row 162 label after saving the prediction.")
    again = json.loads(cli("show", batch, "--sample", "wine-162"))["samples"][0]
    assert again["prediction"] == first["prediction"] and [d["decision"] for d in again["history"]] == ["defer", "class_2"]
    export = Path(work) / "export.json"
    cli("export", batch, export)
    data = json.loads(export.read_text())
    assert data["samples"][-1] == again
    assert data["batch"]["input_sha256"] == hashlib.sha256((ROOT / "examples/inbox.csv").read_bytes()).hexdigest()
    print(json.dumps({"processes": 7, "batch": data["batch"], "sample": again, "export_samples": len(data["samples"]),
                      "test_n": data["held_out_evaluation"]["overall"]["n"]}, indent=2, sort_keys=True))
