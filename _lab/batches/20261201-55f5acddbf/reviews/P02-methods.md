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
