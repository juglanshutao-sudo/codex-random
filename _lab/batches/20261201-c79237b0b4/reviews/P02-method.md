# P02 · Independent methods review · V1

2026-12-01 UTC. Reviewer /root/p01 (independent of P02 implementation). Linux, CPython 3.12.14, NumPy 2.3.5. Commands run from phase-ballot--c792--p02. The report binds to these SHA-256 values.

|Artifact|SHA-256|
|---|---|
|protocol.json|51bce8c0e52d4f226650c3129229a43fbe62c3730979874b342c0ec6374c635d|
|spectral.py|d6ca434fc5ef50f27102850b59cca6460a63ca141b5784b63949889d268a31e8|
|study.py|e33a114db84dc75002b21e0d8d251ac2eeab74bc5d3ad03a70f75c73c29164f4|
|ballot.py|5d25584ac3de361088e919b1c2f8ff8ed4b8a9027212e73567c03b27bf080dec|
|evidence/registered/trials.csv|dd45d0e5ca0f600487e33ffc6b99b6587bb9475ef12416f713ea47efd9eacebd|

## Independent execution

`python -B -m unittest -v` passed 9 tests. Rebuilt the entire study with `python -B ballot.py study <new-temp-dir>`. Byte comparison against the three registered files passed. Reading the raw CSV separately produced primary MAE ratio 0.0631411956864676 and 43/48 counterexamples. The unpadded FFT, periodic Hann, identical frames, all-bin peak search, signed error fields and threshold comparisons conform to the protocol. The noise scale is nominal target power; mixtures are scored against the known stronger component. The phase, SNR and offset cases support descriptive comparisons on the sampled grid.

## Findings and follow-up

**P02-M1 · Missing matched interference control.** The on-grid isolated condition uses 10 dB and fresh phases/noise, whereas the nearby-tone condition uses 30 dB. The registered existence claim holds. Isolating the cost of the interferer requires preserving target phase and noise. I removed the known second component from the 48 already registered frames, leaving every other sample unchanged. Hann quadratic MAE fell from 0.2688013776 bins to 0.0021597828 bins. All 48 frames got worse after adding the interferer; counts above 0.10 bins were 43 with it and 0 without. Suggested owner /root/p02 action: expose the matched control as a secondary analysis and distinguish it from the registered test. Review status: the registered finite claim is supported; matched analysis verified here, pending owner integration.

```python
from study import frame_for
from spectral import estimate
import numpy as np
with_neighbor, without_neighbor = [], []
for rep in range(48):
    _, frame = frame_for(4, 0, rep, 732932)
    rng = np.random.Generator(np.random.PCG64([732932, 4, 0, rep]))
    rng.uniform(0, 2*np.pi)
    phase = rng.uniform(0, 2*np.pi)
    neighbor = .75*np.cos(37.75*np.arange(256)*2*np.pi/256 + phase)
    with_neighbor.append(abs(estimate(frame,8192).quadratic_bin-37))
    without_neighbor.append(abs(estimate(frame-neighbor,8192).quadratic_bin-37))
print(np.mean(with_neighbor), np.mean(without_neighbor))
```

**P02-M2 · Hz conversion underflows on accepted positive rates.** With the rectangular or Hann estimator, calling `estimate(np.cos(2*np.pi*37*np.arange(256)/256), 1e-322)` yields bin 37 and both frequency fields 0.0. `(37/256)*1e-322` is representable as 1.5e-323. The bin-width intermediate underflows. The issue is confined to extremely small rates, outside the published experiment. Suggested owner /root/p02 action: convert dimensionless bin/count to Hz by multiplication and add the reproducer as a regression. V1 status: reproduced, correction awaits retest.
