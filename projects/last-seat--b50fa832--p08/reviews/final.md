# The Last Seat — independent final scientific review

**Verdict: PASS within the scope below.** Project `20261201-b50fa832-P08`. Reviewer task `/root/science_release`. Frozen V3 source commit `5063aac6d34e4b4a91d3e99518f662636e14ad9d`. I reviewed the initial [method](method.md), [reproduction](reproduction.md) and [sources](sources.md) reports, and ran the checks below against `/workspace/scratch/review/5063aac6d34e4b4a91d3e99518f662636e14ad9d/last-seat--b50fa832--p08` using CPython 3.12.14.

The 14-test suite passed. The compressed 29,898-case table, study JSON, official audit, seat ledger and route table all reproduced byte for byte. The exact solver agreed with the oracle on every studied case. The exhaustive grid had 454 finite shortcut overestimates in 25,023 distinct-boundary cases.

**Closed, low (S08-1).** With three states, houses of size 8 and 80 produced five and 77 award-ledger data rows respectively, with six directed routes in both outputs. The README gives the separate counts H−s and s(s−1). The reproduction and method reviews reported no outstanding findings.

**V3 saved certificate.** The verifier accepted the Census witness transferring 20 people from Minnesota to New York and validated the lower bound on 2,450 directions. It rejected nine independently modified saved JSON files with exit 2. Raising the radius to 21 found a change by 20. A radius of 19 with a matching witness amount failed the final allocation. Null and Boolean radii, a changed recipient, missing or inconsistent seat changes, an invalid baseline and an unsupported tie rule all failed. The verifier establishes radius and allocation changes for positive populations, a fixed house, legal single-route transfers, and input-order tie priority. Ancillary displayed priorities and the one-state-addition statistic lie outside this verifier's claim.

## Reproduction commands

From the named source directory, set `out` to an empty writable scratch directory. The generation commands and comparisons below all exited zero.

```sh
python -B -m unittest -q
python -B experiment.py --out "$out"
cmp evidence/cases.csv.gz "$out/cases.csv.gz"
cmp evidence/study.json "$out/study.json"
python -B lastseat.py data/census2020.csv --house 435 --ledger "$out/official_ledger.csv" --pairs "$out/official_routes.csv" > "$out/official_audit.json"
for table in official_audit.json official_ledger.csv official_routes.csv; do
    cmp "evidence/$table" "$out/$table" || exit 1
done
python -B verify_radius.py data/census2020.csv "$out/official_audit.json"
```

## Independent probe

Save the following as `/tmp/p08-release-probe.py` and run `PYTHONPATH=. python -B /tmp/p08-release-probe.py` in the same source directory. The probe exited zero. Its assertions and inputs specify the additional acceptance checks.

```python
import json, subprocess, sys
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
report=json.loads(Path('evidence/official_audit.json').read_text())
def distort(r,key,val):
    d=r
    for k in key[:-1]: d=d[k]
    d[key[-1]]=val
changes=[
    (['radius'],21), (['radius'],None), (['radius'],True), (['radius'],19),
    (['witness','recipient'],'Illinois'), (['witness','seat_changes','Minnesota'],[8,6]),
    (['witness','seat_changes'],{}), (['seats','New York'],27), (['tie_rule'],'later input row')]
with TemporaryDirectory() as d:
    for key,value in changes:
        doc=deepcopy(report); distort(doc,key,value)
        if key==['radius'] and type(value) is int: doc['witness']['people']=value
        path=Path(d)/'saved.json'; path.write_text(json.dumps(doc))
        run=subprocess.run([sys.executable,'-B','verify_radius.py','data/census2020.csv',path],
                           text=True,capture_output=True)
        assert run.returncode==2 and not run.stdout
        print('.'.join(key),value,run.stderr.strip())
    for house in (8,80):
        path=Path(d)
        subprocess.run([sys.executable,'-B','lastseat.py','data/strict-counterexample.csv','--house',str(house),
                        '--ledger',str(path/'ledger.csv'),'--pairs',str(path/'pairs.csv')],check=True,capture_output=True)
        counts=tuple(len((path/(k+'.csv')).read_text().splitlines())-1 for k in ('ledger','pairs'))
        assert counts==(house-3,6)
        print('house / award rows / routes',house,*counts)
```
