"""Check CSV regions against actual sample-accurate FFmpeg cuts."""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
audio = ROOT / "examples/two-pulses.flac"
encoded = subprocess.check_output([sys.executable, str(ROOT / "cuesmith.py"), "--csv", str(audio)])
assert encoded == (ROOT / "examples/regions.csv").read_bytes()
rows = list(csv.DictReader(io.StringIO(encoded.decode("ascii"))))


def decode(*filters):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(audio), *filters, "-f", "s16le", "pipe:1"])


whole = decode()
cuts = []
for r in rows:
    start, end = int(r["start_sample"]), int(r["stop_sample"])
    part = decode("-af", f"atrim=start_sample={start}:end_sample={end}")
    assert part == whole[start * 4:end * 4] and len(part) == (end - start) * 4
    cuts.append(part)
    print(f"T{r['track']} I{r['index']} [{start}, {end}) {len(part)} PCM bytes")
assert b"".join(cuts) == whole
print(f"Rejoined 5 regions reproduce decoded PCM; sha256={hashlib.sha256(whole).hexdigest()}")
