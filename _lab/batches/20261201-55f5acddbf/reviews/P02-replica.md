# P02 TurnWitness · independent reproduction and counterexamples

Reviewer /root/replica independently inspected an isolated git archive of V1 commit `9b889187545ba06bc5861384ac01005fdb22b71a`, project tree `da94a294ad90aa203419960cfb9e21a6b3d88c22`. The reviewer did not author or alter the project, corpus, tests or preregistration. Runtime was CPython 3.12.14, Linux 6.18.64 x86_64. Commands below run from the archived project directory.

## Fixed corpus and sample

`python -B evidence/v0_probe.py` returned determinant −1 exactly and 0.0 in ordinary binary64. `python -B turnwitness.py 0 0 134217728 134217729 134217729 134217730` returned plain 0, exact −1, filtered −1 via exact-cancellation. `python -B -m unittest -v` passed 6/6. `python -B experiment.py > /tmp/repl55/p02-fresh.json` reproduced the corpus fingerprint 35e1dab9dc9e2af9c93442ca2e97ced236fb84086a861909d37294473e9c79d0. I checked every family object field against evidence/v1-primary.json excluding the two timing dictionaries. All fields, including the replayable first-disagreement records, matched exactly.

| Family (512 each) | Fallback count | Finite ordinary disagreements | Ordinary nonfinite |
| --- | ---: | ---: | ---: |
| ordinary | 0 | 0 | 0 |
| near-collinear | 512 | 512 | 0 |
| subnormal | 512 | 509 | 0 |
| scale −600 | 512 | 512 | 0 |
| scale −440 | 1 | 0 | 0 |
| scale +440 | 0 | 0 | 0 |
| scale +600 | 512 | 0 | 512 |

There were no oracle disagreements for filtered/exact. On this host the ordinary-family medians were 530/1,114/4,001 ns (plain/filtered/exact), so the filtered/exact ratio was about 0.278. Near-collinear medians were 482/2,926/2,235 ns, ratio 1.31. H1 and H2 both passed their recorded criteria. Timings through _evaluate apply to six already-validated floats and varied between runs.

## Independent sign reference and scope

My probe used the public `orient` API and a rational, unshifted shoelace sum via Fraction(binary64). For 3,000 finite triples sampled from arbitrary 64-bit words with seed 91342, filtered used 2,755 range fallbacks, 27 cancellation fallbacks and 218 fast results. Plain disagreed or returned indeterminate 1,579 times. A second set of 1,200 translated unimodular determinants spanning random binary exponents [−600,+600] produced 903 cancellation and 297 range fallbacks; plain missed all 1,200. A final 72 triples touched the predecessor, boundary and successor at ±450 guard exponents and values near subnormal/overflow scales, including repeated points and negative zero. Plain missed 10. All 4,272 filtered and all 4,272 exact public API answers matched the independent sign, including guard crossings. The last column of the probe combines indeterminacy and wrong ordinary sign; the fixed-corpus table separates them.

**Verdict.** No reproducible correctness defect in the finite binary64 cases examined. Filter speed depends on corpus and whether parsing cost is counted. Neither the stress sample nor a finite list of tests proves behavior on every platform, or relative speed for real spatial datasets. The implementation's stated binary64 conversion and benchmark scope fit the observed outputs.

## Independent probe source

Save this listing as `probe.py` outside the project and run `PYTHONPATH=. python -B /path/to/probe.py` from the archived directory.

```python
import math,random,struct
from fractions import Fraction
from collections import Counter
from turnwitness import orient
rng=random.Random(91342)
def bitfloat():
    while True:
        x=struct.unpack('>d',rng.getrandbits(64).to_bytes(8,'big'))[0]
        if math.isfinite(x): return x
def sign(row):
    a,b,c,d,e,f=map(Fraction,row)
    lhs=a*d+c*f+e*b-b*c-d*e-f*a
    return (lhs>0)-(lhs<0)
groups={'mixed':[(bitfloat(),bitfloat(),bitfloat(),bitfloat(),bitfloat(),bitfloat()) for i in range(3000)],
        'cancellation':[],'guard':[]}
for i in range(1200):
    n=rng.randrange(1<<27,1<<28)
    x,y=[rng.randrange(-(1<<35),1<<35) for _ in range(2)]
    e=rng.randrange(-600,601)
    groups['cancellation'].append(tuple(math.ldexp(v,e) for v in (x,y,x+n,y+n+1,x+n+1,y+n+2)))
for e in [-451,-450,-449,449,450,451,-1074,1023]:
    for x in [math.nextafter(2.**e,0),2.**e,math.nextafter(2.**e,math.inf)]:
        groups['guard'].extend([(0.,-0.,x,0.,0.,x),(x,x,x,x,x,x),(-x,0.,x,0.,0.,x)])
for key,rows in groups.items():
    path=Counter(); errors=Counter()
    for row in rows:
        s=sign(row)
        for rule in ['plain','filtered','exact']:
            res=orient(row[:2],row[2:4],row[4:],rule)
            if rule=='filtered': path[res.path]+=1
            if res.sign!=s: errors[rule]+=1
    print(key,len(rows),dict(path),dict(errors))
```


## Final retest of mixed timings and reversible scaling

Reviewed from git archive 54272e27534a07dad7ececbf408fdf831129845b, project tree c1f8ba4e86e79f8d4ca699e7d1346fd4853915c3; CPython 3.12.14. `python -B -m unittest -q` passed 10/10. Reran `python -B mixture.py` and `python -B scaling.py`. Removing only environment fields and timing samples/medians/ratios, both complete JSON outputs matched their archived counterparts exactly. All 14 combinations of mixture and order reported the specified fallback count and zero sign disagreements. At 384 of 512 near-collinear points the filtered/exact timing ratios in this run were 0.877 and 0.921 (blocked/shuffled), while at 448 they were 1.455 and 1.134. This identifies only this run's measured crossover interval. V3 reduced exact calls on the ±600 groups from 512 to zero each, and on the subnormal group from 512 to three. The ±1 near-collinear group retained all 512 exact calls. The recorded unsafe scaling witness erases nonzero area, while the guarded normalized predicate preserves its sign.

I reran my 4,272-row independent rational oracle (listing above), replacing 'plain' with 'normalized' in the method list and collecting paths for normalized. There were zero errors for normalized, filtered or exact. Among 3,000 mixed-bit triples only two used scaled-filter, while 29 of the 72 guard-neighbor cases did; 297 rescaled unimodular examples still required the exact cancellation fallback. The extreme-scale-family gain does not generalize to every mixed-exponent input. **Final independent verdict: pass for correctness in this tested binary64 scope; elapsed ratios remain host-specific.**
