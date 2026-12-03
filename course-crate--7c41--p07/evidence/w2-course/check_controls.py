"""Compare each original course ZIP and complete CLI report with the retained controls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

project = Path(__file__).resolve().parents[2]
controls = json.loads(Path(__file__).with_name("six-controls.json").read_bytes())
for name, expected in controls.items():
    package = project / "samples" / (name + ".zip")
    run = subprocess.run(
        [sys.executable, "-B", str(project / "course_crate.py"), str(package), "--format", "json"],
        capture_output=True,
    )
    digest = hashlib.sha256(run.stdout).hexdigest()
    assert hashlib.sha256(package.read_bytes()).hexdigest() == expected["fixture_sha256"], name
    assert (run.returncode, run.stderr, digest) == (expected["exit"], b"", expected["report_sha256"]), name
    print(f"{name}: exit={run.returncode}, report SHA-256={digest}")
