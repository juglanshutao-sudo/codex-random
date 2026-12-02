# Independent method and implementation review

Reviewer /root/narration, 2026-12-01. Revision `84a4301acddc0947dd3a1739c2acee1bf60b68c9`, project `edge-echo--4e0021--p03`. I did not implement this project. Local Linux, CPython 3.12.14, SciPy 1.17.0 and NumPy 2.3.5.

```sh
mkdir -p /tmp/narration-method-84a/edge-echo--4e0021--p03
git archive 84a4301acddc0947dd3a1739c2acee1bf60b68c9:edge-echo--4e0021--p03 | tar -x -C /tmp/narration-method-84a/edge-echo--4e0021--p03
cd /tmp/narration-method-84a/edge-echo--4e0021--p03
python -m unittest -v
```

I checked edge_echo.py against PROTOCOL.md and against the installed SciPy 1.17.0 filtfilt docstring. The four comparators filter the identical bare crop. The padding is 3 times the coefficient count and the harmonic oracle correctly squares the digital Butterworth magnitude. Margin computation tests all indices remaining after a symmetric trim. The half-gap inequality is pointwise, and the README correctly notes that phase repetitions are dependent for the two hidden-step histories.

All 6 product tests passed. `python edge_echo.py study --out /tmp/narration-method-84a/edge-out` followed by `diff -qr /tmp/narration-method-84a/edge-out evidence/study` found byte-identical files. Observed H1, H2 and H3 numerators were 13, 54 and 54; context disagreement reached 5.163e-15 across 1,080 reported method/history cells.

My independent frequency-domain reference uses the exact periodic mirror construction or an 8,192-sample constant guard for the asymptotically held/stepped cases. It multiplies the discrete Fourier transform by the analytic forward/backward magnitude and performs a single inverse transform. Across all 16,128 non-harmonic reference samples, the maximum absolute difference against the published columns was 8.44e-15. This exercises histories where the project's harmonic oracle cannot be used. No methodological blocker. Reproduction does not establish behavior on irregular sampling or real recordings. A research extension can add independently measured histories or vary pad length, leaving these frozen comparisons intact.

## Independent check

Save the following as `/tmp/narration-method-84a/check-edge.py` and execute with Python after the indicated reproduction commands.

```python
import pathlib, collections, csv, gzip
import numpy as np
root=pathlib.Path('/tmp/narration-method-84a')
file=root/'edge-out'/'samples.csv.gz'
with gzip.open(file,'rt') as f:
    grouped=collections.defaultdict(list)
    for row in csv.DictReader(f):
        grouped[tuple(row[k] for k in ['length','phase','order','cutoff','history'])].append(row)
worst=0; cnt=0
for (n,p,o,c,h),rows in grouped.items():
    n=int(n); c=float(c); o=int(o)
    if h=='harmonic': continue
    obs=np.array([float(row['observed']) for row in rows])
    if h=='mirror': seq=np.r_[obs,obs[-2:0:-1]]; offset=0
    else:
        step={'hold':0,'upper':1,'lower':-1}[h]
        seq=np.r_[np.full(8192,obs[0]+step),obs,np.full(8192,obs[-1]+step)]
        offset=8192
    f=np.fft.rfftfreq(len(seq))
    with np.errstate(over='ignore'):
        amplitude=1/(1+(np.tan(np.pi*f)/np.tan(np.pi*c/2))**(2*o))
    got=np.fft.irfft(np.fft.rfft(seq)*amplitude,n=len(seq))[offset:offset+n]
    worst=max(worst,max(abs(got-[float(r['reference']) for r in rows])))
    cnt+=len(rows)
assert worst<1e-10
print('Independent spectral reference samples',cnt,'largest discrepancy',worst)
```
