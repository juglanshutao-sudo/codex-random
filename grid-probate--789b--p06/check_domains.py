"""Re-read each exported checksum witness against the underlying bytes."""
import json
from pathlib import Path
import subprocess
import sys

from checksum import over_ranges

for path in sorted(Path("samples").glob("*.puz")):
    data = path.read_bytes()
    header = data.index(b"ACROSS&DOWN\0") - 2
    output = subprocess.check_output([sys.executable, "grid_probate.py", str(path), "--json",
                                      "--offset", str(header + 14), "--offset", "98"])
    report = json.loads(output)
    for check in report["checks"]:
        assert all(0 <= lo <= hi <= len(data) for lo, hi in check["resolved_ranges"])
        assert over_ranges(data, check["resolved_ranges"]) == check["stored"]
    checksum_field, clue_text = report["offset_traces"]
    assert "CIB" in checksum_field["checksum_storage"]
    if path.name == "corner-1.3.puz":
        assert clue_text["clue_slots"] == ["1A"]
        assert set(clue_text["checksum_inputs"]) == {"global", "masked.text"}
    # A NUL after a clue is structurally inside the field but excluded from text checksum.
    clue = next(f for f in report["fields"] if f["role"] == "clue")
    terminator = json.loads(subprocess.check_output(
        [sys.executable, "grid_probate.py", str(path), "--json", "--offset", str(clue["nul"])]))
    trace = terminator["offset_traces"][0]
    assert trace["fields"] == ["clue"] and trace["checksum_inputs"] == []
print("Three binary exports: all checksum ranges replayed, storage and clue NUL distinguished.")
