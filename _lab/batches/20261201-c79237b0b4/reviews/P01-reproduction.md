# P01 independent reproduction

Reviewer `/root/p06` (Citation Hop author, independent of this research project). Reviewed V1 `875730c1e52319a98914bb2a2766bc612b9aa06c` on Linux, CPython 3.12.14. Ran in a separate directory. Each reviewed file below matched the committed bytes. P02 used NumPy 2.3.5.

## Result

8 tests passed. All three output files matched byte for byte. Independent accumulation of margins and TV confirmed all 256 converged, all 256 improved marginal error at least 100-fold, all separable TV errors were below 1.56e-10, and both interaction medians exceeded 0.04. The two witness tables have identical margins and TV distance 0.8 by direct summation. The four registered conclusions stand.

## Counterexample and requested action

The one-row stress case must return its column targets. Both outputs 1e230 and 1e-128 are representable in binary64. Dividing 1e-50 by 1e308 rounds to zero before multiplying by the target. The program reports a numerical error for a feasible fit. Use an exponent-aware scaling order with an explicit final underflow check and a regression test. Ordinary registered fixtures are unaffected.

## Reproduce the checks

Run in a fresh copy of `raking-bench--c792--p01`.

```sh
python3 -B -m unittest -v
python3 -B bench.py study replay
diff -rq evidence/study replay
```

The dataset comparison exited 0. The following independent diagnostic uses the data generated above.

```sh
python3 -B - <<'PYTHON'
import gzip,json,math,statistics
from collections import defaultdict
from pathlib import Path
from raking import compare
groups=defaultdict(list)
for line in gzip.open('replay/pairs.jsonl.gz','rt'):
    r=json.loads(line); t=r['ipf_table'];truth=r['truth']
    def tv(a,b):
        ma=sum(map(sum,a)); mb=sum(map(sum,b))
        return sum(abs(x/ma-y/mb) for aa,bb in zip(a,b) for x,y in zip(aa,bb))/2
    e=max([abs(sum(x)-y) for x,y in zip(t,r['rows'])]+[abs(sum(x)-y) for x,y in zip(zip(*t),r['columns'])])/sum(r['rows'])
    assert math.isclose(e,r['ipf_error'],abs_tol=1e-14) and math.isclose(tv(t,truth),r['ipf_tv'],abs_tol=1e-14)
    groups[r['bias']].append((e,r['one_error'],tv(t,truth),r['support']))
print("converged", sum(x[0]<=1e-10 for g in groups.values() for x in g), "hundredfold",sum(x[0]*100<=x[1] for g in groups.values() for x in g))
print("separable max TV",max(x[2] for x in groups['separable']))
for name in ('dense','sparse'):
    print(name,statistics.median(x[2] for x in groups['interaction'] if x[3]==name))
try:
    print(compare([[1e308,1e-50]],[1e230],[1e230,1e-128]))
except ValueError as exc:
    print(type(exc).__name__,exc)
PYTHON
```

Observed output:

```text
converged 256 hundredfold 256
separable max TV 1.5501391576605572e-10
dense 0.18999379323504578
sparse 0.16313646051090047
ValueError scaling underflows a positive cell; rescale the input
```

## SHA-256 at review

```text
c7cb9a69f5891b121f3ac4dc64d0daafac0012381be4f86f77e81b836a7b525f  PROTOCOL.md
cccbb18f5593a0a35e6fcffddd33ea70f8998416ff1759f0c18516e9bb62050a  README.md
97c74f989e115c183a1e0589373a1568dd5abb303b460bc900f852c95048f9a8  raking.py
e765711b7cbd1d5b6bd912b450b2ba40d0782eca8ab586fc78666a23d230bb59  bench.py
e1ba5017e4bc271867874224685759cd54e45e3e509d929a07ac7240dc490816  study.py
eea4593319b73de34b0fd4196903e48cbc8cb0a89b58e91c9d3a4b814d955b9e  test_raking.py
8b93afc70e2156925150373f6141243ff8e443f89a36a67295139adbc1d9c783  evidence/study/pairs.jsonl.gz
2352eca44b69f9a39507343ce900e107bb17a57935a3695b0e34ffc31d726592  evidence/study/metrics.csv
f6a1efc5741aa9a8f24a9e9c6c8ab3f4df22e0bd470d6cbe4aa8f8dd2f6b197c  evidence/study/summary.json
```

## Independent V2/V3 retest — closed

Took a fresh copy of the revised project. `sha256sum -c evidence/v3.sha256` passed all seven hashes; core `raking.py` SHA-256 was `1fcfad3b520bcc9357cd1ed4ddabdeb36be1fc1e97b31d92ff48064287cb0367` and `bounds.py` was `20276361264b40b006e33bb6814b369d43591c8ef3b9304c6e1233e3a102e005`. The original extreme one-row input now returns [[1e230,1e-128]] in one sweep with zero reported error. All 13 tests passed; a new `bench.py study replay` matched all original artifacts byte for byte.

Independently checked the new bounds against SciPy 1.17.0 HiGHS linear programs. Used NumPy `default_rng(18891)`, 23 size draws with each dimension between 2 and 5, integer witness entries from 0 through 4 masked by fresh uniform values above 0.4. Derived row/column constraints from the witness and restricted prohibited cells to zero. Minimized and maximized each coordinate separately. All 588 reported interval endpoints agreed to absolute tolerance 1e-8. The numerical issue is closed and this test supports the sharp-bound calculations on additional sparse and dense inputs.
