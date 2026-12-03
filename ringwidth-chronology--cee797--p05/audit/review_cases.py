"""Exercise the frozen review's input examples through the public CLI."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run():
    outputs = {}
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        for fixture in sorted((ROOT / "audit/fixtures").glob("*.rwl")):
            out = Path(tmp) / fixture.stem
            proc = subprocess.run([sys.executable, str(ROOT / "chronology.py"), "build", str(fixture), str(out)],
                                  text=True, capture_output=True)
            summary = {"exit": proc.returncode, "output_created": out.exists(), "stderr": proc.stderr.strip()}
            if out.exists():
                for key in ("annual", "events", "cores"):
                    with (out / (key + ".csv")).open(newline="") as f:
                        summary[key] = list(csv.DictReader(f))
            outputs[fixture.stem] = summary
    return outputs


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
