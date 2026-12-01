# P03 independent reproduction

Reviewer `/root/p06` (Citation Hop author, independent of this research project). Reviewed V1 `875730c1e52319a98914bb2a2766bc612b9aa06c` on Linux, CPython 3.12.14. Ran in a separate directory. Each reviewed file below matched the committed bytes. P02 used NumPy 2.3.5.

## Result

10 tests passed. All three study files matched byte for byte. The shipped auditor accepted 10,240 original blocks. Independent rational comparisons reproduced 64/1089 and 2 and confirmed that payoff-order CDF attained the minimum of the four variances for each case. From p=(1,4,0)/5 and q=(1,0,4)/5 the maximal overlap is 1/5; the middle-common alternative reaches it. The directional conclusions stand.

## Counterexample and requested action

A one-field flip of summary.hypotheses.H2 from true to false still elicited “Verified” and exit 0 from audit.py, despite the exact moments proving H2. Audit the saved preregistered booleans from the checked moments, and add a corruption regression. No unmodified study result was wrong.

## Reproduce the checks

Run in a fresh copy of `urn-coupling--c792--p03`.

```sh
python3 -B -m unittest -v
python3 -B urn.py run --out replay
python3 -B audit.py replay
diff -rq evidence/registered replay
```

The dataset comparison exited 0. The following independent diagnostic uses the data generated above.

```sh
python3 -B - <<'PYTHON'
from pathlib import Path
from fractions import Fraction as F
import json,subprocess,shutil,tempfile
j=json.loads(Path('replay/summary.json').read_text())
for name,case in j['cases'].items():
    m=case['methods']; i=F(m['independent']['variance']); x=F(m['maximal']['variance'])
    print(name,'ratio',x/i if i else 'undefined','payoff minimum',min(F(t['variance']) for t in m.values())==F(m['payoff-cdf']['variance']))
with tempfile.TemporaryDirectory() as d:
    s=Path(d)/'changed';shutil.copytree('replay',s)
    f=s/'summary.json';j['hypotheses']['H2']=False;f.write_text(json.dumps(j))
    r=subprocess.run(['python3','-B','audit.py',str(s)],capture_output=True,text=True)
    print('flipped H2',r.returncode,r.stdout.strip())
PYTHON
```

Observed output:

```text
high-overlap ratio 64/1089 payoff minimum True
middle-common ratio 2 payoff minimum True
identical ratio 0 payoff minimum True
disjoint ratio 1 payoff minimum True
flat ratio undefined payoff minimum True
flipped H2 0 Verified 10240 blocks, their exact moments, and empirical paired summaries.
```

## SHA-256 at review

```text
29ea0b9ac809c88fa73983330fd219d51a4889ede020f768e102f1c4f689809c  docs/protocol.md
cd95536596344f117e1bc5aec876b4588cb9314942c24612a5e336964e57f7d0  README.md
fdd529ca35e6f99819bab9373e5a19e7c8b4a82135b306eb2ea910cbddee62be  urn.py
6cddb3aef0041da7f035f5c1eece78898cb6dcba1362622f2d8a4249d856ccb9  urn_model.py
e5cab3ad12bbd134574e08b0d33c5d4e80bb2c6347074267aa3acb49986a9a07  urn_study.py
f3084ea3bcf9749f9eb0d544f00ad686705c84b00668ea7e2a6c771dd34fe6a3  audit.py
205630ee7dac81dfcca1b60263ac019d9886ed8641ba9955b8390b82a055d974  test_urn.py
d6f385d559d21659cd5760f656fa36ed5aabe6dd2b4c804af95ecf58a115729f  evidence/registered/manifest.json
736e6ab388b9ea1045ec297455401717db6b5160db52c8902082a83d61a98f29  evidence/registered/summary.json
d18d8ae2f1231995a4fafab467de0178c131a1cf5a5c776950dcde96aac955fc  evidence/registered/blocks.csv.gz
```

## Independent V2/V3 retest — closed

On the revised audit.py (SHA-256 `74ccaa7a80197581299ca79c591e76130eabf61182fbcea1093746ae57fdb8b0`), the original one-field H2 corruption now exited 1 with the diagnostic “hypotheses inconsistent with exact results”. Twenty-one tests passed in a fresh project copy. The original flaw in verification coverage is closed.

Also tested the new exact frontier (`urn_frontier.py`, SHA-256 `b11760406017396089cd98ea06554132681b94994e43d1920a8db92d0a58e2ca`) with an independent exhaustive coupling oracle. Used Python `Random(777013)`, 20 triples of payoff values sampled without replacement from −5 through 5; each distribution was obtained from six label draws on A/B/C. For each fixed set of left tickets I enumerated every distinct permutation of the right tickets, calculated agreement and variance rationally for each match, and considered binary mixtures of these points at each half-ticket agreement cutoff. This spans the convex hull of all ticket matchings, with fixed marginals. The program returned the exact independently obtained optimum on all 192 thresholds, including eight where a mixture strictly improves upon any individual feasible permutation.
