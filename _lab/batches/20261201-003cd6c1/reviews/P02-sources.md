# WindowBench · independent review of the research question and sources

**Decision.** The evidence supports the isolated-amplitude and local-peak tradeoff under the declared readout. Preserve the window, bin grid and readout whenever presenting a “resolvable separation.” The same noiseless samples admit accurate amplitude fits on every registered pair when both frequencies are supplied.

Reviewer `/root/review_sources`, 2026-12-02 UTC, batch 20261201-003cd6c1. I did not author the project. Reviewed V1 README, protocol, stages, synthesis, peak and null logic, and archived sample and summary tables.

## Literature and falsification

- Harris’s Table I gives the rectangular half-bin scalloping loss of 3.92 dB and uses separate main-lobe width and sidelobe metrics. Heinzel, Rüdiger and Schilling’s report distinguishes amplitude and spectral density, and studies multiple flat-top designs. SciPy documents the periodic configuration and amplitude-flat design. These sources motivate the comparison; the exact weak-tone false positives belong to this project's chosen peak reader and tolerances. [Harris, Table I](https://www.site2241.net/sdr/Use-of-Windows-for-Harmonic-Analysis-Harris-1978.pdf#page=5) · [Heinzel et al. report and PDF](https://dcc.ligo.org/LIGO-T1400010/public) · [SciPy flattop](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.windows.flattop.html)
- Donnelly and Rust discuss zero padding and tapering to reduce sidelobes. Re-evaluating the same finite record on a denser grid changes which points the reader can inspect. It leaves the sampled observation duration fixed. [NIST publication](https://www.nist.gov/publications/fast-fourier-transform-experimentalists-part-iii-classical-spectral-estimates)
- The protocol fixed a known-frequency search neighborhood, amplitude and valley limits, three offsets, eight phases and strong-only controls. Any stronger isolated flat-top bias on the sampled native grid, or an absence of the predicted pair tradeoff, would count against the stated direction. “Often” has no registered numeric decision boundary, so the strongest defensible pair conclusions report the specific signal conditions and pass counts. The 24 readings per cell represent eight phase cases and three translations on the same dense grid, with three unique matched blanks. This is a deterministic response surface.

## Independent challenge

I joined all 1,944 pair rows to their 243 unique window/condition blank-reader decisions. I recomputed pair, matched-null and net counts for each of the three thresholds. All 243 summary rows matched.

I tested whether two local maxima are necessary for estimating both amplitudes under the exact given signal model. For each of the 648 parameter tuples, I generated its unwindowed complex vector, formed two columns of unit complex exponentials at the generating frequencies, and solved for their complex coefficients by least squares. I applied the same fit to the strong-only vector. Across every tuple the largest absolute amplitude error was 3.22×10⁻¹⁵, largest absent-component amplitude 2.24×10⁻¹⁶ (upper rounded), and largest two-column condition number 1.241. By comparison, at one bin separation and equal strength the three window readouts yield 9, 0 and 0 net passes out of 24. The alternative exploits exactly known frequency and assumes at most those two components. A blind detection or hardware claim would require independently estimated frequencies and a separate evaluation with specified noise and null rates.

## Reproduce the review

Audited V1 SHA-256 fingerprints follow. Project directory is `windowbench--003c--p02`. Run the following block in that directory using CPython 3.12.14 and NumPy 2.3.5. The independent script reads project files without changing them.

```text
93b3df318372cee595e4e3221d29395e022a78dc7651d38a910625b46f72ae94  README.md
53a6f5e0caeaaa4d6ae70aa564f8ed1bdf3887be72f3c5360c0ce8fe535f71b6  evidence/protocol.md
44816a3ed230f4f14cd935bac73d13e180672e1a3a15c120054d47531f077050  results/pairs.csv
a79622ec62a2fd01574de5154fca96eaafb45a557843740af0d21eb843c63868  results/controls.csv
18df6a29a239743baab80529adf49f508970ecc5bc079baad11a7bdd98d1e2bd  results/summary.csv
57e21d057a55a988823b90b8d31c632301061379466e388a97544d502e6785bb  spectral.py
```

```sh
PYTHONPATH=. python -B - <<'PY'
from pathlib import Path
from collections import defaultdict
from csv import DictReader
import numpy as np
def rows(name): return list(DictReader((Path('results')/(name+'.csv')).open()))
raw=rows('pairs')
null={tuple(t[k] for k in ('window','offset','spacing','level_db')): t for t in rows('controls')}
groups=defaultdict(lambda:[0,0,0])
for t in raw:
    key=tuple(t[k] for k in ('window','offset','spacing','level_db'))
    for thresh in (1,3,6):
        pair=int(t[f'pass_{thresh}db'])
        blank=int(null[key][f'pass_{thresh}db'])
        counts=groups[(key[0],key[2],key[3],str(thresh))]
        for i,v in enumerate((pair,blank,pair*(1-blank))): counts[i]+=v
for s in rows('summary'):
    key=tuple(s[k] for k in ('window','spacing','level_db','dip_threshold_db'))
    assert groups[key]==[int(s[k]) for k in ('pair_pass','matched_null_pass','pair_pass_null_fail')]
print('raw rows, null readers, summary cells:',len(raw),len(null),len(groups))
samples=np.arange(256)
worst_amp=worst_null=worst_cond=0.0
for t in (t for t in raw if t['window']=='rect'):
    f0=40.0+float(t['offset'])
    f=np.array([f0,f0+float(t['spacing'])])
    A=np.exp(2j*np.pi*np.outer(samples,f)/256)
    truth=np.array([1., 10**(float(t['level_db'])/20)*np.exp(1j*np.deg2rad(float(t['phase_deg'])))])
    fitted=np.linalg.lstsq(A,A@truth,rcond=None)[0]
    blank=np.linalg.lstsq(A,A[:,0],rcond=None)[0]
    worst_amp=max(worst_amp,np.max(np.abs(abs(fitted)-abs(truth))))
    worst_null=max(worst_null,abs(blank[1]))
    worst_cond=max(worst_cond,np.linalg.cond(A))
print('648 two-column fits: worst absolute amplitude error',worst_amp,'null component',worst_null,'worst condition',worst_cond)
print('example 1 bin equal signals 3dB net counts',[(w,groups[(w,'1','0','3')][2]) for w in ('rect','hann','flat')])
PY
```

Observed output on 2026-12-02 UTC, exit 0.

```text
raw rows, null readers, summary cells: 1944 243 243
648 two-column fits: worst absolute amplitude error 3.219646771412954e-15 null component 2.2306006044937936e-16 worst condition 1.2404738093280894
example 1 bin equal signals 3dB net counts [('rect', 9), ('hann', 0), ('flat', 0)]
```
