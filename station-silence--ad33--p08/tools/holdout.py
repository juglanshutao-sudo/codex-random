"""Remove two known monthly rows from copies, then score at the CLI entry point."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
base = root / "examples/noaa"
omitted = {"USW00014732", "USW00094728"}
with tempfile.TemporaryDirectory(dir=root, prefix=".holdout-") as tmp:
    scratch = Path(tmp)
    copies, changed = [], []
    for path in sorted(base.glob("*.dly")):
        original = path.read_bytes().splitlines(keepends=True)
        kept = []
        for n, line in enumerate(original, 1):
            if path.stem in omitted and line[11:21] == b"202402PRCP":
                changed.append({"station":path.stem, "removed":"202402PRCP", "original_line":n,
                                "original_row_sha256":hashlib.sha256(line).hexdigest()})
            else:
                kept.append(line)
        duplicate = scratch / path.name
        duplicate.write_bytes(b"".join(kept))
        copies.append(duplicate)
    output = scratch / "report"
    subprocess.run([sys.executable, "-B", str(root/"station_silence.py"), *map(str,copies),
                    "--start","2023-12-01","--end","2024-02-29","--element","PRCP","--element","TMAX",
                    "--coverage",str(base/"coverage.csv"),"--out",str(output)],
                   check=True, stdout=subprocess.DEVNULL)
    events = [json.loads(row) for row in (output/"events.jsonl").read_text().splitlines()]
    assert len(changed) == 2 and len(events) == 1
    event, = events
    assert (event["element"],event["start"],event["end"],event["days"]) == ("PRCP","2024-02-01","2024-02-29",29)
    segment, = event["segments"]
    assert set(segment["members"]) == omitted and event["right_boundary"] == "window_edge"
    with (output/"station_gaps.csv").open(newline="") as handle:
        gaps = list(csv.DictReader(handle))
    assert len(gaps) == 2 and all(g["missing_row_days"] == "29" for g in gaps)
    print(json.dumps({"experiment":"synthetic deletion from real copies", "changed":changed,
                      "events":events,"gaps":gaps}, indent=2))
