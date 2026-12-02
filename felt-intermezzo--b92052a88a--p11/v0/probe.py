"""Render the isolated second mode and measure the encoded PCM blocks."""
from pathlib import Path
import csv
import math
import struct
import sys
import wave

RATE = 16000
out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
out.mkdir(parents=True, exist_ok=True)
rows = []
with wave.open(str(out / "node-probe.wav"), "wb") as audio:
    audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
    for material, x in [("open", 0), ("felt-node", 0.5), ("felt-antinode", 0.25)]:
        weight = math.sin(2 * math.pi * x) ** 2
        loss = 1.2 + 4.8 * weight
        signal = [round(12000 * math.sin(2 * math.pi * 587.33 * i / RATE)
                        * math.exp(-loss * i / RATE)) for i in range(20000)]
        audio.writeframes(bytes(3840) + struct.pack("<20000h", *signal))
        def rms(start):
            block = signal[round(start * RATE):round((start + 0.1) * RATE)]
            return math.sqrt(sum(s * s for s in block) / len(block))
        early, late = rms(0.15), rms(0.65)
        rows.append([material, x, round(early, 4), round(late, 4), round(20 * math.log10(late / early), 3)])
with (out / "measurements.csv").open("w", newline="") as dest:
    writer = csv.writer(dest)
    writer.writerow(["state", "x", "early_rms_pcm", "late_rms_pcm", "late_over_early_db"])
    writer.writerows(rows)
print(rows)
if abs(rows[0][-1] - rows[1][-1]) > 0.1 or rows[1][-1] - rows[2][-1] < 12:
    raise SystemExit("criteria failed")
