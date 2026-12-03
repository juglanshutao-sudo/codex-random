"""Exercise the user entry point and its documented errors."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def call(*args):
    return subprocess.run([sys.executable, "rook.py", *args], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    for number, data in enumerate((b"", b"##\n.\n", b".X\n..\n", b"\xff", (b"."*19+b"\n")*19)):
        fixture = root / str(number)
        fixture.write_bytes(data)
        result = call(fixture)
        if result.returncode != 2 or "error:" not in result.stderr or result.stdout:
            raise RuntimeError(f"unexpected rejection for {fixture}: {result}")
    for args in [(root/"missing",), ("examples/blocks.board","examples/separate.board")]:
        result = call(*args)
        if result.returncode != 2 or result.stdout:
            raise RuntimeError(f"expected a recoverable error: {args}")
    result = call("--json","examples/same-row.board","examples/separate.board")
    if result.returncode or [r["legal"] for r in json.loads(result.stdout)] != [12,14]:
        raise RuntimeError(result)
print("7 malformed, missing or unmatched input cases rejected; 4×4 comparison returned 12 and 14")

before = "examples/move-before.board"
after = "examples/move-after.board"
for args in [("--move", before), ("--move", before, before), ("--move", "examples/cycle.board", "examples/blocks.board")]:
    result = call(*args)
    if result.returncode != 2 or result.stdout or "error:" not in result.stderr:
        raise RuntimeError(f"invalid move unexpectedly accepted: {args}")

result = call("--json", "--move", "--hits", before, after)
first, second = json.loads(result.stdout)
effect = second["move_from_first"]
if result.returncode or [effect["gained"], effect["lost"], effect["delta"]] != [0, 1, -1]:
    raise RuntimeError("incorrect signed move")
if first["hit_counts"][0] != 4 or second["hit_counts"][0] != 3 or sum(second["hit_counts"]) != 24:
    raise RuntimeError("incorrect hit spectrum")
result = call("--hits", "--json", "examples/bottleneck.board")
bottleneck = json.loads(result.stdout)[0]
if result.returncode or bottleneck["hit_counts"] != [0,36,0,72,0,12]:
    raise RuntimeError(f"bottleneck spectrum: {bottleneck}")
print("3 invalid moves rejected; signed move, full spectrum, and five-row bottleneck checked through CLI")
