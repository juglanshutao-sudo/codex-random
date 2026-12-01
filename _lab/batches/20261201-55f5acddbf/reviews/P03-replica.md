# P03 DecayBench · independent reproduction and counterexamples

Reviewer /root/replica independently inspected an isolated git archive of V1 commit `1f6b1678644084cf335b54b1dc32eec0899eeb1f`, project tree `91c3f45522c004c43ceef4c0dd537642694af8c7`. The reviewer did not author or alter the project, corpus, tests or preregistration. Runtime was CPython 3.12.14, Linux 6.18.64 x86_64. Commands below run from the archived project directory.

## Preregistered replication

`python -B study.py /tmp/repl55/frozen03` followed by `cmp` on each of grid.csv, adverse.csv, summary.json and example.wav against evidence/v1 returned zero. `python -B -m unittest -v` passed 5/5. For 48/48 paired primary observations the median errors were 1.259769823520047 (baseline) and 0.01083250875171049 (compensated), a relative reduction 0.9914012000053769. The 65 dB group was 0.00851834484 versus 0.00857551451. The double-slope compensated value was 1.568757 s at R² 0.995337 with its truth left blank. `python -B decay.py evidence/v1/example.wav` returned 2.74006894 and 0.71959553 s. These values reproduce the published interpretation and paired coverage denominator.

## Held-out noise law, rate and capture

The public estimate routine was challenged with independently coded bounded-uniform signal and receiver noise (pairwise identical variance), 11,025 Hz, capture 1.65 RT, two new room constants (0.46 and 0.93 s), seeds 240–251. Neither study.measurement nor study.summarize was used. Each level had 24 cases. Median errors use only common evaluated pairs.

| Initial SNR dB | Candidate accepted | Baseline median absolute relative error | Candidate median absolute relative error |
| ---: | ---: | ---: | ---: |
| 30 | 14/24 | 4.84314 | 0.01448 |
| 38 | 24/24 | 0.27416 | 0.00820 |
| 52 | 24/24 | 0.00779 | 0.00770 |

At 30 dB all ten refusals reported endpoint_near_noise_floor. This places a concrete lower-SNR boundary on the 100% coverage result. Constant samples were refused for insufficient_decay_above_floor, an isolated impulse for unobservable_floor. In an out-of-model sample with a 0.3 amplitude plateau at 0.17–0.29 s added to a nominal 0.7 s response, the candidate accepted 0.450001 s, R² 0.827004. A mild amplitude ramp in the final fifth passed the tail guard (0.677836 s, R² 0.999503); alternating large tail blocks were refused. A two-half stationarity check cannot certify a stationary floor. These results delimit the stated models and do not invalidate the frozen result.

## Finding for P03 owner

**Low, malformed container accepted.** Give a mono 16-bit integer-PCM WAVE a data chunk declared as three bytes, with the normal RIFF pad byte. Python wave floors frame count to one and DecayBench accepts it as a valid one-sample capture, returning exit 0 and two unavailable results. A declared fractional frame should trigger the README's format-error path (exit 2), independently of a short valid capture. The existing length check uses the already-rounded frame count. Reproduction:

```python
import struct
from pathlib import Path
fmt = struct.pack('<HHIIHH', 1, 1, 8000, 16000, 2, 16)
payload = b'WAVEfmt ' + struct.pack('<I', 16) + fmt + b'data' + struct.pack('<I', 3) + bytes((1, 0, 255, 0))
Path('/tmp/decay-incomplete.wav').write_bytes(b'RIFF' + struct.pack('<I', len(payload)) + payload)
```

`python -B decay.py /tmp/decay-incomplete.wav` yielded duration_s 0.000125 and reasons incomplete_fit_range and too_short_for_floor.

**Verdict.** Frozen synthetic research and numerical example reproduce. Track malformed-frame handling separately. No calibrated building recording or frequency-band standard has been validated in this review.

## Independent probe source

Save this listing as `probe.py` outside the project and run `PYTHONPATH=. python -B /path/to/probe.py` from the archived directory.

```python
from random import Random
from statistics import median
from collections import Counter
from decay import estimate
def sample(rt,snr,seed,r=11025):
    rnd=Random(seed)
    return [(rnd.uniform(-1,1)*10**(-3*i/(r*rt))+rnd.uniform(-1,1)*10**(-snr/20)) for i in range(round(rt*r*1.65))]
for snr in [30,38,52]:
    errs=[]; coverage=Counter()
    for rt in [.46,.93]:
        for seed in range(240,252):
            d=estimate(sample(rt,snr,seed),11025)
            c,b=d['compensated'],d['baseline']
            coverage[c.get('reason','ok')]+=1
            if c['status']=='ok' and b['status']=='ok': errs.append([abs(b['t20_s']/rt-1),abs(c['t20_s']/rt-1)])
    print(snr,coverage, [round(median(x),5) for x in zip(*errs)] if errs else [])
rt=.7;r=11025
for label in ['constant','impulse','hump','tail_ramp','tail_periodic']:
    x=sample(rt,38,244,r)
    if label=='constant': x=[.1]*len(x)
    if label=='impulse': x=[float(i==0) for i in range(len(x))]
    if label=='hump': x=[v+(0.3 if .17<i/r<.29 else 0.) for i,v in enumerate(x)]
    if label=='tail_ramp': x=[v*(1+1.1*(i-len(x)*.8)/(.2*len(x))) if i>len(x)*.8 else v for i,v in enumerate(x)]
    if label=='tail_periodic': x=[v*(8 if (i//110)%2 else 1) if i>len(x)*.75 else v for i,v in enumerate(x)]
    c=estimate(x,r)['compensated']
    print(label, c)
```
