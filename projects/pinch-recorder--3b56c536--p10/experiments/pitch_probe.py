"""V0: drive an adjacent-turn probe with a short, authored PCM-WAV fixture."""
import json
import math
import struct
import tempfile
import wave
from pathlib import Path

rate, rpm, bins = 37, 41, 8
with tempfile.TemporaryDirectory() as tmp:
    fixture = Path(tmp) / "impulse.wav"
    raw = [0] * 137
    raw[47] = 26000
    with wave.open(str(fixture), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "PCM"))
        stream.writeframes(struct.pack(f"<{len(raw)}h", *raw))
    with wave.open(str(fixture), "rb") as stream:
        pcm = struct.unpack(f"<{stream.getnframes()}h", stream.readframes(stream.getnframes()))

pitches = [95, 40, 110]
radii = [5000, 4905, 4865]
cells = []
for k in range(2):
    for j in range(bins):
        start = j / bins
        end = min((j + 1) / bins, len(pcm)*rpm/(rate*60) - k - 1)
        if end <= start:
            continue
        def width(turn):
            lo = math.floor((turn + start) * rate*60/rpm)
            hi = math.ceil((turn + end) * rate*60/rpm)
            return 5 + 30*max(abs(v) for v in pcm[lo:hi])/32768
        envelope = width(k) + width(k+1)
        def separation(f):
            return radii[k] - f*pitches[k] - (radii[k+1] - f*pitches[k+1])
        lo = min(separation(start), separation(end)) - envelope
        naive = pitches[k] - envelope
        inspected = min(separation(start+(end-start)*i/64) for i in range(65)) - envelope
        cells.append(dict(turn=k, sector=j, envelope_um=envelope, naive_land_um=naive,
                          endpoint_bound_um=lo, independent_sampled_um=inspected))
assert all(abs(c['endpoint_bound_um']-c['independent_sampled_um']) < 1e-9 for c in cells)
assert max(c['naive_land_um']-c['endpoint_bound_um'] for c in cells) >= 50
print(json.dumps(dict(sample_rate=rate, rpm=rpm, bins=bins, frames=len(pcm),
                      samples_per_turn=rate*60/rpm, trials=cells),indent=2))
