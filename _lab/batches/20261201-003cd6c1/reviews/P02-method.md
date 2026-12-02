# WindowBench · independent methods and implementation review

Reviewer `/root/review_method`, batch 20261201-003cd6c1. Reviewed V1 commit `7211c81523e978bb074017f9b031d66aa2b6ed65`. Reviewer did not edit the implementation. Read README, registered protocol, source and CSVs.

**Registered result reproduced.** I synthesized the complex response analytically using finite-length Dirichlet kernels and the published five cosine coefficients. The oracle does not import the project, use an FFT, use SciPy windows, or use its peak finder. For all 1,944 paired records it agrees with all three thresholds for both paired and strong-only controls. Coherent normalization, periodic taper choices, counterfactual sidelobe control, and the deterministic character of the frequencies described in the README meet the protocol. The analytic calculation tests the method independently of the V0 direct-DFT spot checks.

**Actionable sensitivity for V2/V3.** Repeating the primary classification on otherwise identical records with each frequency offset translated by half a dense-grid sample changes 24 of 1,944 paired decisions. Thus the 0/648 sensitivity finding on selected aligned boundaries understates practical sensitivity if extrapolated. At offset 0.25, equal amplitude and two native bins separation, Hann passes 5/8 equally spaced phases versus 181/360 integer-degree phases. The three nominal offsets on the original grid are translations of one shape. Keep the original registered matrix, expose the shift, matched-null results and phase denominator as an additional stress experiment. This tests the numerical sampling concern in Donnelly–Rust and interprets the Harris amplitude-versus-resolution comparison at the reader level.

**Scope.** The archived results and limited registered conclusions pass this audit. The extension above concerns inference from a sparse deterministic matrix. This check does not establish hardware, noise or unknown-frequency detector performance.

## Audited bytes

Project-local inputs and implementation. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

```text
57e21d057a55a988823b90b8d31c632301061379466e388a97544d502e6785bb  spectral.py
55585605ed68f9d8bfd83998dab194c033343d7766ab1f91abca031231950a9f  pairs.py
2d4cf3804cf5a9269a1049a546efaf53b6d68b351af25cd74dd4e6f8cf0936d7  experiment.py
44816a3ed230f4f14cd935bac73d13e180672e1a3a15c120054d47531f077050  results/pairs.csv
a79622ec62a2fd01574de5154fca96eaafb45a557843740af0d21eb843c63868  results/controls.csv
18df6a29a239743baab80529adf49f508970ecc5bc079baad11a7bdd98d1e2bd  results/summary.csv
8369f8e1cfe9ce5d24a495e8a0bd9357f1add7f1122c9aaef7439aefed59f057  results/isolated.csv
53a6f5e0caeaaa4d6ae70aa564f8ed1bdf3887be72f3c5360c0ce8fe535f71b6  evidence/protocol.md
93b3df318372cee595e4e3221d29395e022a78dc7651d38a910625b46f72ae94  README.md
```

## Independent check

From the project directory save the following block as `/tmp/check.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check.py`. This reviewer generated this check independently of the author. The code block is included so the audit survives cleanup of temporary files.

```python
import csv
from functools import cache
from math import pi
from pathlib import Path
import numpy as np

@cache
def components(name, sep, offset, pad):
    # Sample the periodic cosine sum's known finite-length transform.
    x = np.arange(np.floor((40+offset-2)*pad), np.ceil((40+offset+sep+2)*pad)+1)/pad
    coeff = {'rect':[1], 'hann':[.5,-.5], 'flat':[.21557895,-.41663158,.277263158,-.083578947,.006947368]}[name]
    def D(u):
        return np.exp(1j*pi*u*255/256)*np.sinc(u)/np.sinc(u/256)
    def W(u):
        return D(u) + sum(c*(D(u-j)+D(u+j))/(2*coeff[0]) for j,c in enumerate(coeff[1:],1))
    return x, W(40+offset-x), W(40+offset+sep-x)

def judge(spec,x,a,b,level):
    m = np.abs(spec)
    peaks = np.where((m[1:-1]>m[:-2]) & (m[1:-1]>m[2:]))[0]+1
    picks = [sorted((int(i) for i in peaks if abs(x[i]-f)<=.5),key=lambda i:(abs(x[i]-f),i)) for f in (a,b)]
    if not all(picks):
        return [0]*3
    i,j=(p[0] for p in picks)
    if i>=j or abs(20*np.log10(m[i]))>3 or abs(20*np.log10(m[j])-level)>3:
        return [0]*3
    dip=20*np.log10(min(m[i],m[j])/max(1e-300,min(m[i:j+1])))
    return [int(dip>=t) for t in (1,3,6)]

def calc(name, sep, offset, level, phase, pad):
    x,a,b=components(name,sep,offset,pad)
    f=40+offset
    args=x,f,f+sep,level
    pair=judge(a+10**(level/20)*np.exp(1j*pi*phase/180)*b,*args)
    null=judge(a,*args)
    return pair, null

def read(n):
    with (Path('results')/n).open() as f:
        return list(csv.DictReader(f))
def flags(r):
    return [int(r[f'pass_{t}db']) for t in (1,3,6)]

pair_rows=read('pairs.csv')
controls={(r['window'],r['spacing'],r['offset'],r['level_db']):flags(r) for r in read('controls.csv')}
bad=[]
disagree=[]
for r in pair_rows:
    key=tuple(r[k] for k in ('window','spacing','offset','level_db'))
    n,s,o,l,p=r['window'],float(r['spacing']),float(r['offset']),float(r['level_db']),int(r['phase_deg'])
    a,b=calc(n,s,o,l,p,16)
    if a!=flags(r) or b!=controls[key]:
        bad.append((key,p,a,b,flags(r),controls[key]))
    a2,b2=calc(n,s,o+1/32,l,p,16)
    if (a[1] and not b[1]) != (a2[1] and not b2[1]):
        disagree.append((n,s,l,p,o))
print('analytic decision mismatches',len(bad),'of',len(pair_rows),'first',bad[:1])
print('half-step offset perturbation changes',len(disagree),'of',len(pair_rows),'first',disagree[:5])
# Vary phase continuously at a documented threshold.
for s in [1,1.5,2,2.5,3]:
    for n in ['rect','hann','flat']:
        rates=[]
        for mesh in (8,360):
            scores=[calc(n,s,.25,0,i*360/mesh,16) for i in range(mesh)]
            rates.append(sum(a[1] and not b[1] for a,b in scores)/mesh)
        if abs(rates[1]-rates[0])>.06:
            print('phase',n,s,*rates)
```

Observed standard output, exit 0.

```text
analytic decision mismatches 0 of 1944 first []
half-step offset perturbation changes 24 of 1944 first [('rect', 1.5, -12.0, 0, 0.0), ('rect', 1.5, -12.0, 180, 0.0), ('rect', 8.0, -30.0, 270, 0.0), ('rect', 1.5, -12.0, 0, 0.25), ('rect', 1.5, -12.0, 180, 0.25)]
phase hann 2 0.625 0.5027777777777778
```

## Corrigendum after independent V3 retest

The preliminary count of **24/1,944** half-step decision changes above was erroneous. I used strict comparisons against both neighbors, so a two-sample central plateau in the analytic rectangular-window single-tone control could disappear. That changed the matched-null gate. The registered-grid agreement and the original phase count were unaffected.

The independently corrected half-step result is **9/1,944, all Hann**. A plateau-aware analytic oracle finds the same decisions at 1/32 native bin and on both sides displaced by 10⁻⁷ native bins. The FFT reader gives the same nine changes on both sides. On the equal-amplitude, 2-bin Hann case the independently verified result remains **5/8 versus 181/360**. The post-review noise study passes an independent direct-DFT audit on all 3,456 rows. The V1 code and raw stdout above remain part of the original review record. The [V3 final methods report](P02-final.md) contains the replacement oracle, exact revision, commands and raw results. Correction by the original reviewer, `/root/review_method`.
