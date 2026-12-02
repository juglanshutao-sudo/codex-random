"""Expected state is handwritten; commit offsets come only from filesystem sizes."""
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from kiln import inspect

ROOT = Path(__file__).resolve().parent
BATCHES = ["receive", "fire", "stock"]
STATES = [
    {},
    {"clay": "42 kg", "glaze": "blue"},
    {"clay": "30 kg", "firing/温度": "980 °C"},
    {"clay": "28 kg", "firing/温度": "980 °C", "spare": ""},
]


def run():
    checks = {"crash_cuts": 0, "bit_flips": 0}
    with TemporaryDirectory() as directory:
        path = Path(directory) / "inventory"
        ends = [0]
        for name in BATCHES:
            subprocess.run([sys.executable, "-B", str(ROOT / "kiln.py"), "append",
                            str(path), str(ROOT / "examples" / (name + ".json"))],
                           check=True, capture_output=True)
            ends.append(path.stat().st_size)
        raw = path.read_bytes()
        for cut in range(len(raw) + 1):
            path.write_bytes(raw[:cut])
            result = inspect(path)
            index = bisect_right(ends, cut) - 1
            expected = ("clean" if cut in ends else "torn_tail", ends[index], STATES[index])
            actual = (result.status, result.valid_end, result.state)
            if actual != expected:
                raise AssertionError((cut, actual, expected))
            checks["crash_cuts"] += 1
        for offset in range(len(raw)):
            index = bisect_right(ends, offset) - 1
            for bit in range(8):
                bad = bytearray(raw)
                bad[offset] ^= 1 << bit
                path.write_bytes(bad)
                result = inspect(path)
                if (result.status, result.state, result.valid_end) != ("corrupt", STATES[index], ends[index]):
                    raise AssertionError((offset, bit, result))
                checks["bit_flips"] += 1
        checks["file_bytes"] = len(raw)
        checks["commit_ends"] = ends[1:]
    return checks


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
