"""Reproduce the external reviewer's history mutation and signed-count ambiguity."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from engine import Stream
from rules import Program

ROOT = Path(__file__).parent
PROGRAM = Program("input dep/2\noutput reach\nreach(A,B) :- dep(A,B).")


def observations():
    stream = Stream(PROGRAM, check=True)
    row = ["app", "core"]
    stream.update(0, "dep", row, 1)
    row.clear()
    add, = stream.advance(1)
    stream.update(1, "dep", ["app", "core"], -1)
    remove, = stream.advance(2)
    add["added"].clear()
    add["added"].append(("reach", ("forged", "row")))
    remove["removed"].clear()
    remove["removed"].append(("reach", ("wrong", "row")))
    stream.snapshot(0).clear()
    stream.update(2, "dep", ["x", "y"], 1)
    stream.advance(3)
    snapshots = [stream.snapshot(t) for t in (0, 1, 2, 0)]
    expected = [[("reach", ("app", "core"))], [], [("reach", ("x", "y"))], [("reach", ("app", "core"))]]
    yield {"test": "public_records_isolated", "snapshots": snapshots, "ok": snapshots == expected}
    for key, event in [
        ("signed_count", '{"time":0,"relation":"dep","row":["a","b"],"signed_count":-1,"signed_count":1}'),
        ("signed_count", '{"time":0,"relation":"dep","row":["a","b"],"signed_count":1,"signed_count":-1}'),
        ("time", '{"time":8,"relation":"dep","row":["a","b"],"signed_count":1,"time":0}'),
        ("frontier", '{"frontier":200,"frontier":1}'),
    ]:
        result = subprocess.run([sys.executable, str(ROOT / "folio.py"), str(ROOT / "demo/dependency.dl"), "-"],
                                input="\n" + event + '\n{"frontier":1}\n', capture_output=True, text=True)
        message = result.stderr.strip()
        yield {"test": "repeated_" + key, "input": event, "exit": result.returncode, "stdout": result.stdout,
               "stderr": message, "ok": result.returncode == 2 and f"events line 2: duplicate field {key}" in message}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe", action="store_true", help="capture the behavior of an unfixed baseline")
    args = parser.parse_args()
    results = list(observations())
    for item in results:
        print(json.dumps(item, ensure_ascii=False))
    if not args.observe:
        assert all(item["ok"] for item in results)
