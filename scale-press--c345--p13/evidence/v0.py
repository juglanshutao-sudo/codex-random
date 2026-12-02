"""Single-cycle feasibility probe. Writes measurements, optionally the raw WAV."""
import array
import json
import math
import sys
import wave

rate = 12000
steps = (1, 9 / 8, 3 / 2, 2)
samples = array.array("h")
report = []
for degree, expected in [(-4, 60), (-1, 120), (4, 540)]:
    cycle, slot = divmod(degree, len(steps))
    frequency = 180 * 3.0 ** cycle * steps[slot]
    pcm = [round(15000 * math.sin(math.tau * frequency * i / rate)) for i in range(rate)]
    rising = [i for i in range(1, len(pcm)) if pcm[i-1] <= 0 < pcm[i]]
    measured = (len(rising) - 1) * rate / (rising[-1] - rising[0])
    assert abs(measured - expected) < 0.1
    report.append(dict(degree=degree, expected_hz=expected, measured_hz=measured))
    samples.extend(pcm)
if len(sys.argv) == 2:
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(sys.argv[1], "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(samples.tobytes())
print(json.dumps(report, indent=2))
