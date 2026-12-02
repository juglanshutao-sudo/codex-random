# Independent reproduction review — Hidden Peak Quadrature

Reviewer task `/root/r_repro`. Snapshot `05b2726510848b4971d327564f954dd9af59eb0a` at `/workspace/scratch/review/05b2726510848b4971d327564f954dd9af59eb0a/hidden-peak--b50fa832--p05`. Project `P05`. Reviewed December 1, 2026 UTC. The full generator ran from 18:23:08 to 18:23:36 UTC. All experiments used a new directory `/tmp/ember-independent-r-repro-v1/P05` copied from the designated source with pre-existing results and evidence excluded. Runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8.

**Verdict.** The frozen study reproduces. The general-purpose integration API needs a numerical-range correction.

## Reproduction

All 12 tests passed. The regenerated 2,000-case primary comparison gave false-convergence rates of 0.9805 and 0.8545. Its risk ratio of 0.8714941356450792 missed the prespecified threshold of 0.5. The row-level archive check replayed 43 traces. Fresh commands from the isolated project directory follow. All these commands exited zero.

```sh
python -B -m unittest -v
python -B experiment.py run --out results
python -B analyze.py --out results
python -B verify.py --out results
python -B figure.py --out results
python -B pilot.py > results/pilot.json
```

I compared the SHA-256 of every regenerated file below to the same filename in the snapshot's `evidence/` directory. CSV totals count data rows after the header. The flag MATCH denotes byte equality, including compressed bytes for gzip and image bytes for PNG.

```text
atlas.png 43eadf51b3a700151526487b6f5a4bad8410514d85c53511c802fce435b8743a MATCH
cases.csv.gz 43b1a606535f0bf28b4eb67afd4895b7ebbec56fd20ca766106e46872ab233d1 MATCH rows=3832
pilot.json 3a590cf2554db69dfdf8afd6fd4ad5e7b55d86425ef660168160b87475ea87bc MATCH
result.json b1fa1ec93b7a559ac7cd5eed488ec3401c55c51120324ab53299b47a77671939 MATCH
summary.csv 9edded67aea3aa8328ac55bcdcb8da06b9f2e0bcb800188e7063ef8601eebdf4 MATCH rows=1502
traces.json f3519a82b0260c4f519d088e39e31587cd9466d200327a57528ecb87a659a5e8 MATCH
trials.csv.gz 7cba0f9172f192e56360308d84df02ea7fa18a18db8df5a63cf8d4db119d6435 MATCH rows=105968
```

## Counterexamples and input handling

**Pass, independent oscillating control.** The smooth nonnegative function `sin(32πx)²` integrates to 1/2. Its zeros coincide with the 33-node initial scout grid. At 129 maximum calls, the stopping scout returned 1.54e−29 after 33 calls, with indicator 9.13e−31. A forced scout spent all 129 but returned 0.0625. The 129-call midpoint returned 0.49999999999999967. This extends the missed-signal example to a smooth periodic integrand and shows that additional calls alone give no universal guarantee. Rejecting a 32-call ceiling for the 33-node policy also worked cleanly.

**Open, medium severity for the reusable API.** A finite constant `2.0**1022` has the same finite exact integral over the unit interval. With cap 129, the adaptive and forced scout paths returned a nonfinite estimate and indicator. The midpoint path raised `OverflowError`. The panel forms large weighted sums before multiplying by interval width and the fixed integrator sums values before dividing by the call count. Reorder or scale these operations to avoid unnecessary overflow, add finite-output validation and test representable integrals at extreme scales. The frozen integrands stay in the normal scale range and their regenerated outputs are identical.

The following review-only driver ran as `python -B boundary.py` from the isolated project directory. Outputs and hashes above were obtained independently of the author's evidence logs.

```python
import subprocess,sys
from quadrature import adaptive,uniform
from math import pi,sin
for name,run in [('adaptive',lambda f:adaptive(f,129,panels=8)),('midpoint',lambda f:uniform(f,129)),('forced scout',lambda f:adaptive(f,129,panels=8,force=True))]:
 for fn in [lambda x:2.0**1022,lambda x:sin(32*pi*x)**2]:
  try:
   a=run(fn); print(name,str(a.estimate),a.indicator,a.status,len(a.samples))
  except ArithmeticError as err: print(name,type(err).__name__,str(err))
p=subprocess.run([sys.executable,'-B','experiment.py','trace','stress-128-6','scout32','--cap','32'],capture_output=True)
print('invalid cap',p.returncode,p.stderr.decode().splitlines()[-1],'stdout bytes',len(p.stdout))
```

```text
adaptive nan nan budget 129
adaptive 1.5380475254532664e-29 9.125734734508616e-31 tolerance 33
midpoint OverflowError intermediate overflow in fsum
midpoint 0.49999999999999967 None budget 129
forced scout nan nan budget 129
forced scout 0.06250000000000006 1.3124161426735206e-10 budget 129
invalid cap 2 experiment.py: error: budget is too small for the requested initial panels stdout bytes 0
```
