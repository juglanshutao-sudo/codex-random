"""Verify exact decimal JSON digits through the public CLI in a fresh process."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def probe(power, at_boundary, mode):
    coord = "1" + "0" * power
    expected = "1" + "0" * (2 * power)
    threshold = expected if at_boundary else "0"
    data = '{"a":[[0,0]],"b":[[-' + coord + ',0]],"threshold_sq":' + threshold + '}'
    cmd = [sys.executable, "-B", str(Path(__file__).with_name("leash.py"))]
    cmd.extend(["--certificate"] if mode == "compare" else ["--mode", "decide"])
    env = {**os.environ, "PYTHONINTMAXSTRDIGITS": "4300"}
    proc = subprocess.run(cmd, input=data, capture_output=True, env=env, text=True)
    row = dict(coordinate_power=power, threshold_at_optimum=at_boundary,
               mode=mode, exit_code=proc.returncode, stderr=proc.stderr.strip())
    if proc.returncode:
        return row
    # Preserve the decimal token verbatim, and distinguish it from a quoted string.
    result = json.loads(proc.stdout, parse_int=lambda token: ("number", token))
    assert result["threshold_sq"] == ("number", threshold)
    assert result["reachable"] is at_boundary
    assert result["visited_cells"] == ("number", "1")
    assert result["first_dead_row"] == (None if at_boundary else ("number", "0"))
    if mode == "compare":
        assert result["exact_sq"] == ("number", expected)
        for key in ("greedy", "certificate"):
            witness = result[key]
            assert witness["maximum_sq"] == ("number", expected)
            assert witness["path"] == [[("number", "0"), ("number", "0")]]
            assert witness["first_bottleneck"]["points"][1][0] == ("number", "-" + coord)
        row["exact_digits"] = len(expected)
        row["decimal_sha256"] = hashlib.sha256(result["exact_sq"][1].encode()).hexdigest()
    return row


def main():
    rows = [probe(power, equal, mode) for power in (2150, 2200, 5000)
            for equal in (False, True) for mode in ("compare", "decide")]
    print(json.dumps(rows, indent=2, ensure_ascii=False))
    return any(r["exit_code"] for r in rows)


if __name__ == "__main__":
    sys.exit(main())
