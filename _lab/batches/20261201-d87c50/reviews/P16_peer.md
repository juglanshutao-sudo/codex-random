# P16 independent physics and baseline review

Reviewer /root/p12, 2026-12-01 UTC, independent archive of 3db73f019a32390d43441ec71a7b9dacc8b513a4. Fresh `python -B bearings.py examples/classroom.json --out /tmp/bearings`, `python -B verify.py /tmp/bearings` and `python -B probe.py` passed all six scenes and all 2,160 directions. The saved WAVs, arrays, curves and plots were reopened. Matplotlib created a temporary writable font cache.

I read the actual board-8k pressure data and divided the FFT coefficient of mic 1 by that of mic 0 at 420 Hz. The measured phase lead was +0.2457783625724642 rad. Physical projection predicts +2π·420·0.04·cos(37°)/343 = +0.24577836257245841 rad. For the stored line-whistle data, independently steering the 3430 Hz bin at −120°, −60°, +60° and +120° produced normalized coherent amplitudes within 1.4e−15 of one. The mirror and grating ambiguities are present in the signal.

**Medium — the integer-delay comparison depends on arbitrary map coordinates.** With the exact published pressure samples, add (0.017 m,0.023 m) to every board microphone coordinate. Geometry, relative flight times, and fractional peak are physically identical. V1's 8 kHz integer best plateau moves from 21°–57° to 4°–12°, dropping the true 37° entirely. Rounding absolute delays before selecting a common delay reference introduces a direction-dependent rounding difference between microphones. The README names the origin convention, but students editing array coordinates can misattribute the result to sample rate or aperture. Choose an explicit physical reference microphone or centered array before integer rounding, and compare translated copies on the same pressure. If retaining a fixed external time origin is a lesson objective, expose it and quantify its effect. Fractional picking was +37° in both cases.

```python
import json, numpy as np
from model import scan
p = np.load("evidence/classroom/board-8k/pressure.npy")
m = np.array(json.load(open("examples/classroom.json"))["arrays"]["board"])
angles = np.arange(-180,180)
for offset in ([0,0], [.017,.023]):
    a = scan(p,m+offset,angles,343,8000,integer=True)
    print(angles[np.isclose(a, a.max(), rtol=1e-12, atol=0)])
```
