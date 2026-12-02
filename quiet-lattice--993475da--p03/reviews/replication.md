# Independent reproduction and counterexample review

Reviewed project **P03** at `864d26c6623eff7aba84551ccb30f66187b8d600` on 2026-12-01. Reviewer task ID `/root/research_reproduce`. All 13 files were copied into a fresh temporary directory after comparison against the Git-tree blob IDs. Environment was CPython 3.12.14 with NumPy 2.3.5. Paths below are relative to the snapshot.

## Reproduction

```sh
mkdir output
python quiet_lattice.py experiment --out output/default
python quiet_lattice.py demo --out output/default
python quiet_lattice.py trial --sine 2.25 --trial 0 --out output/tone.csv
python quiet_lattice.py trial --dc 0.5 --trial 6 --out output/dc.csv
python evidence/probe.py > output/probe.txt
cmp evidence/probe.txt output/probe.txt
for f in output/default/*; do cmp "$f" "evidence/${f##*/}"; done
wc -l output/*.csv output/default/*.csv
sha256sum output/default/*
```

The three experiment CSVs, decision JSON, waveform, demo excerpt and V0 output all matched byte for byte. Each full trial export contained 16,384 samples. The tone CSV SHA-256 was `0aedce448d80e12f5543da4cb2ab94cea723725965ed631f3e2a62090c6f2409`; the decision JSON hash was `5c3f783743f5c3d088c51574ca7138b41a14cb8ee71c7a529ed26fd5fd368f6e`. The stored decisions were H1 refuted and H2 supported on the finite grid. SciPy's independent one-sample KS for exported subtractive DC trial 6 at 0.5 LSB was 0.00698263, with variance 0.08289835. This single-trial sample size differs from the archived pooled check.

## Scope finding · Record length changes the threshold decision

I projected the error onto cosine and sine reference waves directly, then repeated the experiment at twice the coherent record length while keeping sample rate, tone frequency, amplitude, phase, trial count and generator family fixed. The longer case uses the same master seed with its longer array-shaped random draw. No parameters were refit.

| Samples | TPDF reduction, dB | Subtractive reduction, dB | Both at least 20 dB |
| ---: | ---: | ---: | --- |
| 16,384 | 18.1002735 | 23.1506850 | No |
| 32,768 | 20.8573371 | 26.5449545 | Yes |

The default projection reproduced the FFT measurement. Integrated broadband power in eight selected bins depends on bin width. The numerical H1 verdict therefore belongs to the specified estimator and record length. **Severity** is informational because the README already states the finite-record restriction. A useful closure for broader interpretation would retain both lengths and describe their different bin widths. No correction to the frozen decision is indicated.

## Scope finding · Synchronization and the input both matter

An independent stream (master 191, trial 0) gave subtractive DC error variance 0.082534 at x=0.25 LSB. Replacing the decoder draw with the previous sample's draw increased variance to 0.268243. At integer x=0, both gave 0.082946 in this circular-shift test because every stored code was zero. At x=127.5, 8,067 out of 16,384 samples saturated, the mean error was −0.496437, and the variance stayed near 1/12. A variance-only rail check would miss the bias. These observations support the documented synchronization and no-overload limits.

```sh
python - <<'PY'
import numpy as np
from quiet_lattice import draws,quantize,SIZE,sine,SEED,TONE_BIN
for level in [0.,0.25,2.25,127.5,-128.5]:
    u,v=draws(191,0)
    x=np.full(SIZE,level)
    code,decoded,sat=quantize(x,'sub',u,v)
    wrong=code.astype(float)-np.roll(u,1)-x
    print(level, 'saturations',sum(sat.tolist()), 'synced var',np.var(decoded-x),'shifted var',np.var(wrong),'synced mean', np.mean(decoded-x))
# independently repeat sine projection at fixed Hz with 1 versus 2 record lengths
for multiple in [1,2]:
    N=multiple*SIZE; k=multiple*TONE_BIN; t=np.arange(N)/N
    x=2.25*np.sin(2*np.pi*k*t+.123)
    power={'plain':[],'tpdf':[],'sub':[]}
    for trial in range(12):
        rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([SEED,trial])))
        u,v=rng.uniform(-.5,.5,(2,N))
        for m in power:
            e=quantize(x,m,u,v)[1]-x
            # cosine/sine amplitudes independently evaluate Fourier power via the geometric projection
            power[m].append(sum(2*(np.mean(e*np.cos(2*np.pi*h*k*t))**2+np.mean(e*np.sin(2*np.pi*h*k*t))**2) for h in range(2,10)))
    print(N,*[10*np.log10(np.mean(power['plain'])/np.mean(power[m])) for m in ['tpdf','sub']])
PY
```

## Independent V3 retest

Reviewer task `/root/research_reproduce` reran revision `17bb76dd1bba3a5c1da4ecf7edd6aff014cd36e0` on 2026-12-01 from its 25 Git-verified files in a fresh directory. CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8 were used.

```sh
python -m unittest -v
python diagnostics.py --out output/diagnostics
python plot_diagnostics.py output/diagnostics output/diagnostics/diagnostics.png
for f in output/diagnostics/*; do cmp "$f" "evidence/${f##*/}"; done
python quiet_lattice.py experiment --out output/v1
python quiet_lattice.py demo --out output/v1
for f in output/v1/*; do cmp "$f" "evidence/${f##*/}"; done
wc -l output/diagnostics/*.csv
sha256sum output/diagnostics/*
```

All three tests passed. All four V3 CSVs and the figure were byte-identical, as were the six earlier experiment and demo artifacts. The 3,456-row coefficient CSV SHA-256 was `fd152811abec555de2205a36b32bb8205ce1b5b4c22be3c971773c792fb67a45`. I explicitly averaged the 1,128 distinct trial-pair cross-products for each method and length using these stored complex values. Across all nine groups, the maximum discrepancy from the coherent-power column was 3.47e−18 LSB².

**Verdict**. The follow-up reproduced both sensitivities from the V1 review. At 16,384, 32,768 and 65,536 samples, the 48-trial TPDF reductions were 17.89, 21.00 and 23.81 dB. At half an LSB, the synchronized decoder's MSE was 0.08329 and the one-sample-late decoder's was 0.33313 LSB². For each of plain, TPDF and subtractive encoders using zero perturbations, the binary64 neighbors and exact tie around 0.5 LSB produced [0, 1, 1]. The reported rounding defect is closed for that boundary and the tested rails.
