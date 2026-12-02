"""Fourteen-tooth proof: transfer on alternate half-turnstiles."""
from pathlib import Path
import math
import struct
import wave

root = Path(__file__).parent
sr = 8000
audio = [[0, 0] for _ in range(sr * 3)]
energy = 0
rows = ["pulse,tooth,energy_after,release"]
for k in range(14):
    tooth = k % 7
    if tooth in (0, 2, 5):
        energy += 2
    released = tooth == 6 and energy >= 5
    if released:
        energy -= 5
    rows.append(f"{k},{tooth},{energy},{int(released)}")
    for j in range(720 if released else 240):
        t = j / sr
        val = math.sin(math.tau * t * (280 if released else 1020)) * math.exp(-t * (40 if released else 180))
        audio[300 + 1500*k+j][k % 2] = int(val * 9000)
assert energy == 2 and sum(row.endswith(",1") for row in rows[1:]) == 2
(root / "trace.csv").write_text("\n".join(rows) + "\n")
with wave.open(str(root / "bench.wav"), "wb") as w:
    w.setparams((2, 2, sr, 0, "NONE", "not compressed"))
    w.writeframes(b"".join(struct.pack("<hh", *frame) for frame in audio))
print("14 pulses; gated releases at 6 and 13; energy left = 2.")
