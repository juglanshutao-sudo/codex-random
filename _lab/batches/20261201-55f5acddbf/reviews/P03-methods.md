# P03 · DecayBench implementation and methods review

Reviewer /root/methods, independent of the owner and the other two research reviewers. Project code and tests were read from a private `git archive` of commit `1f6b1678644084cf335b54b1dc32eec0899eeb1f`, project tree `91c3f45522c004c43ceef4c0dd537642694af8c7`. CPython 3.12.14 on Linux x86_64. No changes to implementation, package tests or experimental evidence.

## Methods and findings

**Finding M1, low, finite-amplitude library input.** `estimate([1.,1.,2**-537],8000)` raises `ValueError('math domain error')`. The final positive energy divided by the initial energy rounds to 0 before the logarithm. The API promises finite amplitudes and returns structured unavailable diagnostics for insufficient fit samples. Recheck a sharp decay and normal measurements using a stable logarithm or explicit underflow handling. This edge lies beyond the dynamic range of the supported integer PCM WAV encodings.

**Finding M2, low, file-validation boundary.** Starting from a one-frame 16-bit stereo PCM WAV, set RIFF size to 42, set data chunk size at byte 40 to 5, append two bytes `01 00` (one audio byte and the RIFF pad). `python decay.py t.wav` exited 0 with duration 0.000125 s and two zero-energy diagnostics. A five-byte data chunk cannot contain an integral number of four-byte frames. `getnframes()` floors the byte count and reading only that count hides the partial frame. The owner should either reject incomplete frames through the CLI or document permitted truncation. Retest valid odd-size mono 8-bit data plus RIFF padding separately.

I traced the two fitted time windows, the signed noise-subtracted energy integral, and the analytic exponential remainder from the first omitted sample. This matches the declared one-pass model. The reference comparison with full integration, subtraction, truncation and residual correction in Guski and Vorländer matches the arms' stated relationship. Both use the same broadband signal and normalized -5 to -25 dB interval. Ground truth, seed reuse, rejected rows and matched denominators are explicit. The 65 dB control did slightly worse for the candidate; the large pooled improvement combines different SNR regimes. The changing noise and two-slope fixtures do not establish performance for all nonstationary tails.

I recomputed all three group medians and the combined test from CSV estimates and generating RT; all 48 primary values are present. Clean 0.8 s envelopes at 8 and 44.1 kHz fit to 0.8 s with the baseline, while the candidate flagged a declining tail. A new seed at 25 dB rejected the candidate endpoint. The same seed at 35, 42 and 65 dB produced 0.7021, 0.7007 and 0.7006 s for a generating 0.7 s. `python -B decay.py evidence/v1/example.wav` reproduced the archived JSON byte-for-byte.

**V1 verdict.** The registered numerical comparison stands. The owner has two bounded error-handling findings for repair/retest. No accuracy conclusion about a real acoustic space follows from this experiment.

## Independent inputs, commands and observed outputs

Run from the extracted `decay-bench--55f5--p03` directory. Save the following independent checker outside the project as `../check03.py`.

```sh
PYTHONPATH=. python -B ../check03.py
python -B -m unittest -v
```

<details><summary>Checker source</summary>

```python
import math, statistics, json
from pathlib import Path
from csv import DictReader
from decay import estimate
from study import measurement
base=Path('evidence/v1')
rows=list(DictReader((base/'grid.csv').open()))
for snrs in ((35,42),(35,),(42,),(65,)):
 r=[x for x in rows if int(x['initial_snr_db']) in snrs]
 err=lambda x,k:abs(float(x[k+'_s'])-float(x['generating_rt_s']))/float(x['generating_rt_s'])
 med=[statistics.median(err(x,k) for x in r if x[k+'_s']) for k in ('baseline','compensated')]
 print('strata',snrs,'n',len(r),'refusals',sum(not x['compensated_s'] for x in r),'medians',*med,'reduction',1-med[1]/med[0])
for rate in (8000,44100):
 rt=.8
 data=[10**(-3*i/(rate*rt)) for i in range(2*rate)]
 out=estimate(data,rate)
 print('clean envelope',rate,'baseline',out['baseline']['t20_s'],'candidate',out['compensated'].get('reason',out['compensated']['t20_s']))
for snr in (25,35,42,65):
 xs=measurement(.7,snr,10029)
 o=estimate(xs,8000)
 print('held-out seed 10029',snr,[o[k].get('reason',o[k]['t20_s']) for k in ('baseline','compensated')])
try: print('abrupt finite tail',estimate([1.,1.,2**-537],8000))
except ValueError as exc: print('abrupt finite tail',repr(exc))
```

</details>

```text
strata (35, 42) n 48 refusals 0 medians 1.259769823520047 0.010832508751710442 reduction 0.991401200005377
strata (35,) n 24 refusals 0 medians 2.657341237342483 0.012524306440442532 reduction 0.9952869032157241
strata (42,) n 24 refusals 0 medians 0.07690492428298135 0.009091045786298046 reduction 0.8817885087195925
strata (65,) n 24 refusals 0 medians 0.008518344838734742 0.008575514510835991 reduction -0.006711359211625911
clean envelope 8000 baseline 0.7999999999999586 candidate nonstationary_tail
clean envelope 44100 baseline 0.799999999999959 candidate nonstationary_tail
held-out seed 10029 25 [5.435306637537941, 'endpoint_near_noise_floor']
held-out seed 10029 35 [2.4530372682860766, 0.7020723114112551]
held-out seed 10029 42 [0.756183876504737, 0.7007069396808381]
held-out seed 10029 65 [0.7008597730917897, 0.7005666839094733]
abrupt finite tail ValueError('math domain error')
test_channels_and_integer_widths (test_decay.DecayTests.test_channels_and_integer_widths) ... ok
test_cli_reports_wav_and_rejects_damaged_header (test_decay.DecayTests.test_cli_reports_wav_and_rejects_damaged_header) ... ok
test_exact_geometric_envelope (test_decay.DecayTests.test_exact_geometric_envelope) ... ok
test_hard_inputs (test_decay.DecayTests.test_hard_inputs) ... ok
test_noisy_recovery_and_scale_invariance (test_decay.DecayTests.test_noisy_recovery_and_scale_invariance) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.235s

OK
```
