"""Regression from the V1 review: different beats must stay different in the time score."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
score = json.loads((ROOT / "examples/crossing.json").read_text())
score.update(theme_end=1000.003, end_second=6, anchors=[dict(label="Late meeting", beat=1000.001, second=4)])
score["theme"] = [dict(beat=beat, length=length, pitch=pitch, velocity=90) for beat, length, pitch in
                 [(0, 1, 60), (1000.001, .0006, 65), (1000.002, .0008, 68)]]
for v in score["voices"]:
    v["profiles"] = [[1, 1], [1, 1]]

with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    path = Path(tmp) / "case.json"
    path.write_text(json.dumps(score))
    out = Path(tmp) / "take"
    for args in [("render", path, out), ("verify", out)]:
        subprocess.run([sys.executable, "-B", ROOT / "canon.py", *args], check=True, stdout=subprocess.DEVNULL)
    with (out / "events.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for row in rows[:3]:
        print(row["voice"], row["beat"], row["release_beat"], row["on_tick"], row["off_tick"], flush=True)
    assert len(rows) == len(score["voices"]) * len(score["theme"])
    for row, note in zip(rows, score["theme"] * len(score["voices"])):
        assert float(row["beat"]) == note["beat"], row
        assert float(row["release_beat"]) == note["beat"] + note["length"], row
    print("All 9 beat pairs round-trip exactly.")
