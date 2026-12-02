# P02 · final independent methods review

**Decision: approved in the stated scope.** Independent reviewer `/root/review_method`. Reviewed implementation revision `c89f5a2a4036a2170fc91d4ec2dc81167907ccc6`, batch 20261201-003cd6c1. The reviewer wrote only independent audit material. The runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

**Correction and V2 decision.** My V1 post hoc report of 24 grid-shift flips used a strict two-neighbor predicate, which discards a flat maximum in a noiseless rectangular-window matched control. The correct count is 9/1,944, all Hann. I independently rounded the analytic Dirichlet amplitude at 10⁻¹² for locating plateaus only, compared adjacent unequal runs, and used the lower middle sample for a plateau. Original magnitudes are retained for amplitude and dip gates. The nine decisions match at exactly half a padded sample and with perturbations of ±10⁻⁷ native bins. The normal FFT-based entry point also agrees for both perturbations. Independently tested phase decisions agree for all 360 degrees, giving 5/8 on the sparse grid and 181/360 on the fine grid.

**V3 noise audit.** For each of 96 seeds, I regenerated frequency offset, phase and circular Gaussian noise, formed the line spectra analytically, and separately evaluated a direct matrix DFT of the tapered noise. The same realization enters each signal and paired null. For all 3,456 measurements the independently scored pair, null and net flags agree. All 36 summary rows agree. The high-SNR and low-SNR changes in the README are reproducible for the chosen four line configurations. Results concern a known-frequency reader, specified rectangular/Hann/five-cosine tapers, seeded complex additive noise, and the measured record length. The original registered aligned-grid conclusions stand.

## Reproduction and package checks

I ran `python -B -m unittest -q` in the project directory; 7 test groups passed. For the extended experiment the following commands reproduced the archived data byte for byte. The comparison exited 0 with empty output.

```sh
python -B windowbench.py sensitivity --out /tmp/r003-method/challenge
python -B windowbench.py noise --out /tmp/r003-method/challenge
diff -rq results/challenge /tmp/r003-method/challenge
```

```text
16× FFT half-grid shift: {'rect': 0, 'hann': 9, 'flat': 0}; Hann, 2 bins, equal level: 181/360 phases
3456 paired readouts, 96 independent seeds per condition
```

## Independent executable oracle

From the project directory save this script as `/tmp/check_final.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check_final.py`. Expected outcomes are the archived metrics quoted above, witness consistency, and zero decision discrepancies within stated numerical precision.

```python
from itertools import groupby
from collections import Counter
from pathlib import Path
import csv
import numpy as np
from functools import cache

base=Path('results/challenge')
def rows(name):
    return list(csv.DictReader((base/name).open()))
coeffs={'rect':[1],'hann':[.5,-.5],'flat':[.21557895,-.41663158,.277263158,-.083578947,.006947368]}
x=np.arange(36*16,52*16+1)/16
def D(u):
    return np.exp(1j*np.pi*u*255/256)*np.sinc(u)/np.sinc(u/256)
@cache
def W(name,f):
    c=coeffs[name]; u=f-x
    return D(u)+sum(a*(D(u-i)+D(u+i))/(2*c[0]) for i,a in enumerate(c[1:],1))
def assess(z,f,s,l):
    m=np.abs(z)
    # Quantize local-peak detection (not dB gates) so roundoff cannot delete either end of a plateau.
    t=np.rint(m*1e12).astype(np.int64)
    left=np.r_[0, np.where(t[1:]!=t[:-1])[0]+1]; right=np.r_[left[1:]-1,len(m)-1]
    i=left[1:-1]; j=right[1:-1]
    peaks=((i+j)//2)[(t[i]>t[i-1])&(t[j]>t[j+1])]
    selected=[]
    for q in [f,f+s]:
        candidates=peaks[abs(x[peaks]-q)<=.5]
        if not len(candidates): return 0
        selected.append(candidates[np.argmin(abs(x[candidates]-q))])
    a,b=selected
    return int(a<b and abs(20*np.log10(m[a]))<=3 and abs(20*np.log10(m[b])-l)<=3 and min(m[a],m[b])>=10**(.15)*min(m[a:b+1]))
def flags(name,f,s,l,p,noise=0):
    central=W(name,f)+noise
    secondary=W(name,f+s)*np.exp(1j*p*np.pi/180)*10**(l/20)
    pair=assess(central+secondary,f,s,l); null=assess(central,f,s,l)
    return (pair,null,int(bool(pair and not null)))
table=rows('half_step.csv')
for eps in (-1e-7,0,1e-7):
    flips=Counter(); differing=0
    for r in table:
        name=r['window']; f=40+float(r['offset']); args=float(r['spacing']),float(r['level_db']),float(r['phase_deg'])
        before=flags(name,f,*args)[2]
        after=flags(name,f+1/32+eps,*args)[2]
        differing+= after!=int(r['half_step'])
        if before!=after: flips[name]+=1
    print('epsilon',eps,'flips',dict(flips),'vs saved after',differing)
phase=rows('phase.csv')
results=[flags('hann',40.25,2,0,p) for p in range(360)]
print('phase mismatches',sum(a!=tuple(map(int,[r['pair_pass'],r['null_pass'],r['net']])) for a,r in zip(results,phase)),
      'pass8',sum(r[2] for r in results[::45]),'pass360',sum(r[2] for r in results))
time=np.arange(256)
E=np.exp(-2j*np.pi*x[:,None]*time/256)
tapers={name:sum(a*np.cos(2*np.pi*j*time/256) for j,a in enumerate(c)) for name,c in coeffs.items()}
summary=Counter(); discrepancies=0
for seed,records in groupby(rows('noise.csv'),key=lambda r:int(r['seed'])):
    rng=np.random.default_rng(seed)
    offset=rng.uniform(0,.5);phase=rng.uniform(0,360)
    z=(rng.standard_normal(256)+1j*rng.standard_normal(256))/np.sqrt(2)
    spectra={n:E@(t*z)/sum(t) for n,t in tapers.items()}
    for r in records:
        n=r['window']; s=int(r['spacing']); l=int(r['level_db']); snr=int(r['strong_snr_db'])
        pred=flags(n,40+offset,s,l,phase,10**(-snr/20)*spectra[n])
        scores=tuple(int(r[k]) for k in ('pair_pass','null_pass','net'))
        discrepancies+=pred!=scores
        for k,v in zip(('pair_pass','null_pass','net'),pred):summary[n,s,l,snr,k]+=v
print('noise decisions mismatched',discrepancies,'of',len(rows('noise.csv')))
print('noise summary mismatches',sum(any(summary[r['window'],int(r['spacing']),int(r['level_db']),int(r['strong_snr_db']),k]!=int(r[k]) for k in ('pair_pass','null_pass','net')) for r in rows('noise_summary.csv')))
# Exercise the normal FFT-based decision implementation just to either side of the exact grid tie.
import sys
sys.path.insert(0,str(Path.cwd()))
from sensitivity import accepted
from spectral import tone,window_tapers
from experiment import signal_pair
taps=window_tapers()
for e in (-1e-7,1e-7):
    total=0; disc=0
    for r in table:
        at=float(r['offset'])+1/32+e
        s=float(r['spacing']); l=float(r['level_db']); p=float(r['phase_deg'])
        recovered=accepted(signal_pair(at,s,l,p),tone(40+at),taps[r['window']],40+at,s,l)[2]
        total+=recovered!=int(r['registered'])
        disc+=recovered!=int(r['half_step'])
    print('FFT perturbation',e,'flip count',total,'vs saved after',disc)
```

Observed output, exit 0.

```text
epsilon -1e-07 flips {'hann': 9} vs saved after 0
epsilon 0 flips {'hann': 9} vs saved after 0
epsilon 1e-07 flips {'hann': 9} vs saved after 0
phase mismatches 0 pass8 5 pass360 181
noise decisions mismatched 0 of 3456
noise summary mismatches 0
FFT perturbation -1e-07 flip count 9 vs saved after 0
FFT perturbation 1e-07 flip count 9 vs saved after 0
```

Reviewed file SHA-256.

```text
327021a53f24adea23ca87a25cfd3cfb24e938c8def6afe789fcf0095c2b27e2  sensitivity.py
55585605ed68f9d8bfd83998dab194c033343d7766ab1f91abca031231950a9f  pairs.py
57e21d057a55a988823b90b8d31c632301061379466e388a97544d502e6785bb  spectral.py
e5688dc7af2e9b34c63bf3e52540534f646d5e1e0b41fcf3d07eb960c2669e07  experiment.py
3b46b4e45b2240f17e1a1e394430f51643543d906eeaee2a0f82c42d586afa0d  results/challenge/half_step.csv
cbf1d69240700687548bc697cc2c0d0012fbf2403e9ff335fea3bbbf7dc431f4  results/challenge/phase.csv
17db04abf44d75e656e0b97f7db6b33684975434cab7f02a1e4265b35907cf49  results/challenge/noise.csv
10a5674f202b949c7e4529d109479557281ba71e4a8a8b5b77b88b4b4842d636  results/challenge/noise_summary.csv
```
