"""Exercise CLI report collisions, a complete retry and a fresh destination."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    trace = root / "batches.csv"
    original = (HERE / "data/hand.csv").read_bytes()
    trace.write_bytes(original)
    command = [sys.executable, "-B", str(HERE / "commit_window.py"), str(trace),
               "--close-us", "1000", "--out"]
    def generate(folder):
        return subprocess.run(command + [str(folder)], capture_output=True).returncode
    assert generate(root) == 2 and trace.read_bytes() == original
    report = root / "new-report"
    assert generate(report) == 0
    first = {p.name: p.read_bytes() for p in report.iterdir()}
    assert generate(report) == 0
    assert {p.name: p.read_bytes() for p in report.iterdir()} == first
    incomplete = root / "incomplete"
    incomplete.mkdir()
    (incomplete / "requests.csv").mkdir()
    assert generate(incomplete) == 2
    assert sorted(p.name for p in incomplete.iterdir()) == ["requests.csv"]
print("Source preserved, complete retry identical, failed publication leaves old contents intact.")
