"""Run both Java Sound decoders, including a second bell with no warning preset."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def run(args):
    subprocess.run(args, cwd=root, check=True)


if __name__ == "__main__":
    run(["java", "tests/DecodeClassroom.java", "examples/classroom"])
    run(["java", "tests/DecodePractice.java", "examples/classroom"])
    with tempfile.TemporaryDirectory() as tmp:
        doc = json.loads((root / "examples/classroom.json").read_text())
        del doc["methods"]["PB"]["announce"]
        path = Path(tmp) / "no-warnings.json"
        path.write_text(json.dumps(doc))
        output = Path(tmp) / "treble"
        run([sys.executable, "-B", "tower.py", "render", str(path), str(output), "--follow", "1"])
        run(["java", "tests/DecodePractice.java", str(output), "1", "no-warning"])
