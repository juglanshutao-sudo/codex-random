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
