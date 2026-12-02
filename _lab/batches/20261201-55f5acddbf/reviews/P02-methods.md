# P02 · TurnWitness implementation and methods review

Reviewer /root/methods, independent of the owner and the other two research reviewers. Project code and tests were read from a private `git archive` of commit `9b889187545ba06bc5861384ac01005fdb22b71a`, project tree `da94a294ad90aa203419960cfb9e21a6b3d88c22`. CPython 3.12.14 on Linux x86_64. No changes to implementation, package tests or experimental evidence.

## Methods and findings

I evaluated the guarded translated determinant against an independent `Fraction(float)` determinant, exact arithmetic on the same six already-rounded coordinates. The checker exercised 400 independent-exponent triples, 400 determinant-unit cases across exponent shifts, 400 matched-exponent triples and 45 repeated/boundary triples. All permutations and both robust methods had the expected sign, giving 14,940 decisions. The private filter accepted 142 of 2,400 mixed-exponent permutations and 2,400 of 2,400 common-exponent permutations. Exact fallback retained correct signs on the others.

I checked the design's floating-point argument. Every nonzero admitted difference is between 2^-450 and 2^450, so nonzero rounded products fall safely in the normal range. The resulting absolute roundoff bound scales with the sum of magnitudes and the range guard diverts overflow or subnormal differences. The integer path uses the common power-of-two lattice; the registered reference decodes bits and sums six shoelace terms. This is the fast-sign/extra-precision structure discussed in the project's Shewchuk reference. The seven ordered runs rotate method position and exclude parsing and the oracle from all arms. Performance results concern these Python implementations and the entered coordinate corpus.

**V1 verdict.** No method defect observed. The benchmark rerun `python -B experiment.py` gave corpus digest `35e1dab9dc9e2af9c93442ca2e97ced236fb84086a861909d37294473e9c79d0`, H1/H2 both true, and every non-timing field in every family matched archived evidence. Local ordinary-case medians were 714.9 ns plain, 1241.6 ns filtered, 4136.2 ns exact. No inference about all possible hardware rounding modes, alternative native libraries or field incidence. Any revised rescaling path needs an independent retest.

## Independent inputs, commands and observed outputs

Run from the extracted `turn-witness--55f5--p02` directory. Save the following independent checker outside the project as `../check02.py`.

```sh
PYTHONPATH=. python -B ../check02.py
python -B -m unittest -v
```

<details><summary>Checker source</summary>

```python
import random, math
from fractions import Fraction as Q
from collections import Counter
from turnwitness import orient
from itertools import permutations
rng=random.Random(881342)
counts=Counter()
def check(points,family):
 (x,y),(b,c),(h,k)=[tuple(map(Q,p)) for p in points]
 det=(b-x)*(k-y)-(h-x)*(c-y)
 sign=(det>0)-(det<0)
 for indices in permutations(range(3)):
  pts=[points[i] for i in indices]
  parity=sum(indices[i]>indices[j] for i in range(3) for j in range(i+1,3))
  want=sign*(-1)**parity
  for arm in ('exact','filtered'):
   got=orient(*pts,arm)
   assert got.sign==want,(points,indices,arm,want,got)
   counts[family,arm,got.path]+=1
for _ in range(400):
 pts=[tuple(math.ldexp(rng.uniform(-1,1),rng.randrange(-1074,1025)) for _ in range(2)) for _ in range(3)]
 check(pts,'mixed')
for _ in range(400):
 e=rng.randrange(-448,426)
 n=rng.randrange(2**23,2**27)
 pts=[(0.,0.),(math.ldexp(n,e),math.ldexp(n+1,e)),(math.ldexp(n+1,e),math.ldexp(n+2,e))]
 check(pts,'unit')
for _ in range(400):
 e=rng.randrange(-439,439)
 pts=[tuple(math.ldexp(rng.uniform(-1,1),e) for _ in range(2)) for _ in range(3)]
 check(pts,'common')
for e in (-1074,-451,-450,-449,448,449,450,451,1023):
 v=2.**e
 for x in (0., -0.,math.nextafter(v,0.),v,math.nextafter(v,math.inf)):
  check([(x,0.),(0.,x),(x,0.)],'repeat')
for k,c in sorted(counts.items()): print(*k,c)
print('sign+permutation checks',sum(counts.values()))
```

</details>

```text
common exact integer 2400
common filtered filter 2400
mixed exact integer 2400
mixed filtered exact-cancellation 22
mixed filtered exact-range 2236
mixed filtered filter 142
repeat exact integer 270
repeat filtered exact-cancellation 192
repeat filtered exact-range 78
unit exact integer 2400
unit filtered exact-cancellation 694
unit filtered exact-range 6
unit filtered filter 1700
sign+permutation checks 14940
test_conversion_semantics (test_turnwitness.OrientTests.test_conversion_semantics) ... ok
test_directions (test_turnwitness.OrientTests.test_directions) ... ok
test_invalid_cli (test_turnwitness.OrientTests.test_invalid_cli) ... ok
test_lost_unit (test_turnwitness.OrientTests.test_lost_unit) ... ok
test_oracle_and_differential (test_turnwitness.OrientTests.test_oracle_and_differential) ... ok
test_subnormal_and_overflow (test_turnwitness.OrientTests.test_subnormal_and_overflow) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.066s

OK
```

## Independent V3 methods retest · 2026-12-02

Reviewed commit `54272e27534a07dad7ececbf408fdf831129845b`, project tree `c1f8ba4e86e79f8d4ca699e7d1346fd4853915c3`. Original independent methods reviewer, CPython 3.12.14, Linux x86_64. Extracted a clean archive, reran the V1 checker above and executed `python -B -m unittest -v`.

**Disposition: pass.** The V1 review had no open method defects. I extended its independent rationals-and-permutations checker to the normalized public method. It passed 22,410 decisions across all three arms and 648 extra decisions at exponent spreads 394, 395, 396 and 397, covering adjacent representable values on both sides of the guard. I traced the new branch: division by an exact power of two keeps every originally nonzero coordinate normal in the scaled window; wider inputs retain the integer path. Duplicate or nearly collinear scaled inputs still use exact arithmetic where warranted.

`python -B scaling.py` reproduced every non-timing result, including zero mismatches and a reduction from 512 exact calls to 0 in each of the two extreme scaling families. `python -B mixture.py` reproduced the input counts, order labels, fallbacks and discrepancy counts for all 14 cells. Individual timing samples depend on host load and were excluded from equality checks.

Observed output:

```text
common exact integer 2400
common filtered filter 2400
mixed exact integer 2400
mixed filtered exact-cancellation 22
mixed filtered exact-range 2236
mixed filtered filter 142
repeat exact integer 270
repeat filtered exact-cancellation 192
repeat filtered exact-range 78
unit exact integer 2400
unit filtered exact-cancellation 694
unit filtered exact-range 6
unit filtered filter 1700
sign+permutation checks 14940
common exact integer 2400
common filtered filter 2400
common normalized filter 2400
mixed exact integer 2400
mixed filtered exact-cancellation 22
mixed filtered exact-range 2236
mixed filtered filter 142
mixed normalized exact-cancellation 22
mixed normalized exact-range 2220
mixed normalized filter 142
mixed normalized scaled-filter 16
repeat exact integer 270
repeat filtered exact-cancellation 192
repeat filtered exact-range 78
repeat normalized exact-cancellation 192
repeat normalized scaled-exact-cancellation 78
unit exact integer 2400
unit filtered exact-cancellation 694
unit filtered exact-range 6
unit filtered filter 1700
unit normalized exact-cancellation 694
unit normalized filter 1700
unit normalized scaled-exact-cancellation 2
unit normalized scaled-filter 4
sign+permutation checks 22410
extra threshold sign/permutation checks 648
scale-600 exact calls {'filtered': 512, 'normalized': 0}
scale+600 exact calls {'filtered': 512, 'normalized': 0}
----------------------------------------------------------------------
Ran 10 tests in 0.227s

OK
```

<details><summary>Additional reproducible checks</summary>

The P02 supplemental block below extends the original checker by adding normalized to its arm tuple. Store the fresh scaling output at ../scaling.json first. Run in the pinned project with `PYTHONPATH=. python -B ../extra02.py`.

```python
for high in (-600,-10,950):
 for gap in (394,395,396,397):
  h=math.ldexp(0.5,high)
  l=math.ldexp(0.5,high-gap)
  for v in (h,math.nextafter(h,0.),math.nextafter(h,math.inf)):
   check([(v,0.),(0.,l),(v,l)],'threshold')
print('extra threshold sign/permutation checks',sum(c for (f,m,p),c in counts.items() if f=='threshold'))
import json
fresh=json.load(open('../scaling.json'))
old=json.load(open('evidence/v3-scaling.json'))
for key in ('corpus_sha256','scaling_criterion_supported_on_this_run','stress','unsafe_scaling_counterexample'):
 assert fresh[key]==old[key]
for k,r in fresh['primary'].items():
 for name in ('paths','n','exact_calls','oracle_mismatches','first_error'):
  assert r[name]==old['primary'][k][name]
for k in ('scale-600','scale+600'):
 print(k,'exact calls',fresh['primary'][k]['exact_calls'])
```

</details>
