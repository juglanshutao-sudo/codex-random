"""Run from the P01 freeze with python -B /path/to/probe.py."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def check(label, erased, expected):
    case = dict(groups=4, depth=3, source_hex=bytes(range(12)).hex(), erased_slots=erased)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "case.json"
        source.write_text(json.dumps(case))
        cmd = [sys.executable, "-B", "loom.py", "replay", str(source)]
        result = subprocess.run(cmd, capture_output=True, text=True)
    print(label, case, "returncode", result.returncode)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)["layouts"]["round_robin"]
    print("counts_by_group", data["erased_data_by_group"], "unknown", data["unknown_source_ids"])
    assert data["unknown_source_ids"] == expected
    assert all(v is None or v == i for i, v in enumerate(data["decoded_source_bytes"]))

print(sys.version)
check("RFC 8627 Figure 6 source packets 2 and 6", [1, 5], [3, 4])
check("two distinct residue classes", [0, 3], [])
check("same residue and complete parity", [0, 4], [0, 1])
check("repair lost as well", [0, 3, 12], [0])
check("first burst wider than group count", [0, 1, 2, 3, 4, 8], [0, 1, 2])
print("PASS")
