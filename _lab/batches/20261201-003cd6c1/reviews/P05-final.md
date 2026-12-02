# Binround · independent final verification

Reviewer `/root/review_practical`, UTC 2026-12-02. The coordinator identified the source as `cc6aa85`. File SHA-256 values below identify the reviewed implementation and reference outputs. The reviewer wrote temporary inputs and outputs outside the project and ran CPython 3.12.14.

**Decision.** Approve the cutoff buying and projected-shortage workflow. Eight tests passed, both deposited example exports matched by byte, and the fractional timeline challenge passed under six input permutations. A negative daily projection is a warning about outstanding movements at their due dates. The input has no timestamps for intraday sequencing or past fulfillment.

## Documented entry points

Run from `binround--003c--p05` in a fresh shell. All output comparisons succeeded. The test runner reported `Ran 8 tests in 0.595s` and `OK`.

```sh
set -e
t=$(mktemp -d)
export CHECK_DIR="$t"
python3 -B -m unittest discover -s tests -v
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 -o "$t/buy.csv"
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 --format json -o "$t/audit.json"
cmp "$t/buy.csv" examples/buy-sheet.csv
cmp "$t/audit.json" examples/audit.json
```

## Independent adversarial reproduction

Use the same shell and working directory as above. This invokes separate processes through the public commands and reopens their results.

```sh
python3 -B - <<'PY'
import csv, hashlib, json, os, random, subprocess, sys
from decimal import Decimal
from pathlib import Path
t = Path(os.environ['CHECK_DIR'])
def write(dst, rows):
    with dst.open('w', newline='') as fp:
        csv.writer(fp).writerows(rows)
def plan(fmt, day='2026-12-07'):
    p = subprocess.check_output([sys.executable, '-B', 'binround.py', t/'b.csv', t/'m.csv',
                                 '--through', day, '--format', fmt], text=True)
    if fmt == 'json':
        return json.loads(p)
    return list(csv.DictReader(p.splitlines()))
bh='bin sku supplier issue_unit pack_unit pack_size min_packs on_hand minimum target'.split()
mh='ref bin sku kind status due quantity unit'.split()
write(t/'b.csv',[bh,['A','X','S','m','roll','0.250001',0,'0.000002',1,10]])
rows=[
 ['r2','A','X','reservation','firm','2026-12-02','1.000006','m'],
 ['p2','A','X','receipt','firm','2026-12-02',4,'roll'],
 ['r3','A','X','reservation','firm','2026-12-03','0.000001','m'],
 ['p3','A','X','receipt','pending','2026-12-03',10,'roll'],
 ['p7','A','X','receipt','firm','2026-12-07',5,'roll'],
 ['r8','A','X','reservation','firm','2026-12-08',99999,'m']]
history = []
for seed in range(6):
    random.Random(seed).shuffle(rows)
    write(t/'m.csv',[mh,*rows])
    report = plan('json')
    row, = report['lines']
    ledger=report['daily_balances']
    closes=[r['closing'] for r in ledger]
    assert closes==['0','-0.000001','1.250004']
    assert [r['references'] for r in ledger]==[['p2','r2'],['r3'],['p7']]
    assert (row['decision'],row['order_packs'],row['lowest_projected_balance'],row['first_negative_close'])==('hold',0,'-0.000001','2026-12-03')
    identity=report['snapshot_id']
    assert plan('csv')[0]['snapshot_id']==identity and plan('json','2026-12-06')['snapshot_id']!=identity
    history.append(identity)
print('6 order permutations,',len(set(history)),'distinct input-bound IDs;',closes,'hold; first negative 2026-12-03')
print('one late and one pending movement excluded; same-day close zero; exact 0.000001 shortage retained')
PY
```

Observed output, with all assertions passing.

```text
6 order permutations, 6 distinct input-bound IDs; ['0', '-0.000001', '1.250004'] hold; first negative 2026-12-03
one late and one pending movement excluded; same-day close zero; exact 0.000001 shortage retained
```

## SHA-256 fingerprints

```text
7bc32e6506a93a76114f69aee2a5cde52bafa91eaf8e506a57a1ce6bf680542a  binround.py
4c02da557a1ee0f6ca9932d97863954f46f46aa45e316a78cb5ee1271e3919d3  replenishment.py
2f89c0319bacea16ab1740824641cf6f8853401a3f5fa9efbd8cf2571466a696  README.md
83d3777901be72e4405bd16d493d2ba68684ba840b2f873d23a3425156491f66  examples/buy-sheet.csv
890614ce88d8792ab0529700934f9fb9ae34a7743d1ca9653a6418d7eb9b606b  examples/audit.json
```
