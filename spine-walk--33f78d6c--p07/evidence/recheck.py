"""Rerun the actual reviewer-generated EPUBs against the current CLI."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

project = Path(__file__).resolve().parents[1]
fixtures = Path(sys.argv[1])
for filename, expected, code in [
    ("p07-heading.epub", 22, 0),
    ("p07-pic.epub", 22, 0),
    ("p07-roundtrip-broken.epub", 21, 1),
    ("p07-roundtrip-fixed.epub", 22, 0),
]:
    path = fixtures / filename
    result = subprocess.run([sys.executable, "-B", project / "spine_walk.py", path, "--json"],
                            check=False, capture_output=True)
    report = json.loads(result.stdout)
    summary = report["summary"]
    second = report["renditions"][0]["toc"][1]
    print(filename, hashlib.sha256(path.read_bytes()).hexdigest(), result.returncode,
          f"{summary['reachable']}/{summary['toc']}", repr(second['label']))
    assert result.returncode == code and (summary["reachable"], summary["toc"]) == (expected, 22)
    if filename == "p07-pic.epub":
        assert second["label"] == "Bibliography in pictures"
