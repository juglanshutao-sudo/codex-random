# WindowBench · independent reproduction and counterexample

Reviewer `/root/review_reproduce`, batch 20261201-003cd6c1, 2026-12-02 UTC. I verified all 19 project files against their Git blob IDs under commit `7211c81` and ran the isolated copy. CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8.

## Frozen run and result labels

```sh
python -B -m unittest -v
python -B windowbench.py run --out ../fresh
python -B plot_results.py ../fresh
diff -rq results ../fresh
```

All seven tests passed. All eight generated files matched byte-for-byte, including the SVG and example time/frequency series. The half-bin biases are −3.922343037, −1.423622806 and −0.009777924 dB. The selected 16×/64× grid test gives zero changes out of 648. Independently joining the 1,944 paired readings to the 243 control rows on window, offset, spacing and level reproduced all four count fields in all 243 summary rows for thresholds 1, 3 and 6 dB. The recomputation accumulated [1, pair_pass, null_pass, pair_pass×(1−null_pass)] for every phase at each threshold.

The CLI labels these “243 unique matched controls.” There are 243 distinct *condition-specific readouts* of nine strong-only windowed spectra, generated from three distinct time-domain records. Spacing and nominal weak level change the evaluation, while the strong-only frequency and window determine the spectrum. The README states that three offsets are reused over eight phases within a group. The CLI phrase could be clearer about waveform reuse across groups. It matters for anyone tempted to interpret the false-alarm denominator as independent records.

## Near-coincident, opposing-phase pair

I entered this legal off-matrix condition through the public example command:

```sh
python -B windowbench.py example --offset 0 --spacing .01 --level-db 0 --phase 180 --padding 16 --out ../near
```

Two unit complex tones separated by only 0.01 native bins start in antiphase. Over the 256-sample record their maximum combined magnitude is only 0.0625762018664. All three paired and all three null decisions were 0. Rectangular and Hann lacked two qualifying peak locations. Flat-top admitted two local maxima with a 0.002219 dB valley, below the 3 dB criterion. This is a boundary where a “two local maxima” decision alone could be misleading.

I independently evaluated the rectangular DFT of the closed-form input at every exported grid point. The exported waveform agreed within 1e−12, the maximum magnitude on the exported rectangular band was 0.0312897899691, and the maximum spectral discrepancy against the direct sum was 5.11e−14. Reproduction after the command above:

```python
import csv, numpy as np
from pathlib import Path
def read(name):
    with (Path('../near')/name).open() as f:
        return list(csv.DictReader(f))
n = np.arange(256)
x = np.exp(2j*np.pi*40*n/256)*(1-np.exp(2j*np.pi*.01*n/256))
saved = [complex(float(r['real']),float(r['imag'])) for r in read('waveform.csv')]
spectrum = read('spectrum.csv')
freq = np.array([float(r['bin']) for r in spectrum])
direct = np.abs(np.exp(-2j*np.pi*np.outer(freq,n)/256)@x)/256
actual = np.array([float(r['rect_pair']) for r in spectrum])
print(np.max(np.abs(x-saved)), np.max(np.abs(direct-actual)))
```

The registered results survive these checks. The comparison measures a supervised peak/valley criterion on deterministic finite records. A noise false-alarm rate would require a different dataset and denominator.
