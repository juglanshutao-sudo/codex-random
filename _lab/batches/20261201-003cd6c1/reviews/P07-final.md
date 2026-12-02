# Crate AIs · independent final verification

Reviewer `/root/review_practical`, UTC 2026-12-02. The coordinator identified the source as `704b62e1a88157e0c4544e9eb5cf4460e59c7c67`. File SHA-256 values below identify the reviewed implementation and reference outputs. The reviewer wrote temporary inputs and outputs outside the project and ran CPython 3.12.14.

**Decision.** Approve the supported single-scan and grouped-pallet workflows. Fourteen tests passed. The seven-case transcript, the successful receipt and the mixed-pallet rejection reproduced the deposited files byte for byte. The error example returned 2 and produced zero stdout bytes. Group membership is supplied by the receiving operator. Separate physical pallets with compatible fields could still be combined if the user groups their scans incorrectly.

## Documented entry points

Run from `crate-ais--003c--p07` in a fresh shell. All output comparisons succeeded. The test runner reported `Ran 14 tests in 0.719s` and `OK`.

```sh
set -e
t=$(mktemp -d)
export CHECK_DIR="$t"
python3 -B -m unittest -v
python3 -B demo.py > "$t/receipt.txt"
cmp "$t/receipt.txt" examples/receipt.txt
python3 -B crate_ai.py pallet --year 2026 --require 02,37,10,15 < examples/pallet.json > "$t/pallet.json"
cmp "$t/pallet.json" examples/pallet-receipt.json
code=0
python3 -B crate_ai.py pallet --year 2026 < examples/mixed-pallet.json > "$t/no-receipt" 2>"$t/rejected.json" || code=$?
test "$code" -eq 2 && test ! -s "$t/no-receipt"
cmp "$t/rejected.json" examples/mixed-pallet-errors.json
```

## Independent adversarial reproduction

Use the same shell and working directory as above. This invokes separate processes through the public commands and reopens their results.

```sh
python3 -B - <<'PY'
import itertools, json, os, subprocess, sys
from pathlib import Path
t=Path(os.environ['CHECK_DIR'])
def cmd(op, payload):
    return subprocess.run([sys.executable,'-B','crate_ai.py',op,'--year','2026'],input=payload,capture_output=True,text=True)
carriers=['(00)006141411234567890',']d20206400001111196','(37)000036','(10)LOT\\(A\\)','(37)000036']
for perm in [carriers,list(reversed(carriers)),[carriers[i] for i in [2,1,3,0,4]]]:
    p=cmd('pallet',json.dumps(perm));assert p.returncode==0,p.stderr
    data=json.loads(p.stdout)
    assert data['fields']['10']['value']=='LOT(A)' and data['fields']['37']['interpreted']==36
    for ai,field in data['fields'].items():
        for origin in field['origins']:
            source=perm[origin['carrier']-1]; a,b=origin['value_span']
            assert source[a:b].replace('\\(','(').replace('\\)',')')==field['value']
    assert len(data['fields']['37']['origins'])==2
conflict=carriers+['(37)36']
p=cmd('pallet',json.dumps(conflict));assert p.returncode==2 and not p.stdout
origins=json.loads(p.stderr)['error']['issues'][0]['occurrences']
assert [(x['carrier'],x['value']) for x in origins]==[(3,'000036'),(5,'000036'),(6,'36')]
for op in ('inspect','bracket','encode'):
    p=cmd(op,'(01)09520123456788(10)LOT-A(10)LOT-B')
    assert p.returncode==2 and not p.stdout
    pair=json.loads(p.stderr)['error']['occurrences']
    assert [(x['value'],x['span']) for x in pair]==[('LOT-A',[18,27]),('LOT-B',[27,36])]
p=cmd('pallet',json.dumps([carriers[0],carriers[2]]));r=json.loads(p.stderr)
assert p.returncode==2 and not p.stdout and any(x['code']=='missing_association' and x['ai']=='37' for x in r['error']['issues'])
print('3 scan orderings; two observed 000036 = 36 units; escaped LOT(A) source slices verified')
print('cross-carrier values and origin numbers',[(x['carrier'],x['value']) for x in origins])
print('inspect/bracket/encode all rejected LOT-A and LOT-B; missing 02 association rejected atomically')
PY
```

Observed output, with all assertions passing.

```text
3 scan orderings; two observed 000036 = 36 units; escaped LOT(A) source slices verified
cross-carrier values and origin numbers [(3, '000036'), (5, '000036'), (6, '36')]
inspect/bracket/encode all rejected LOT-A and LOT-B; missing 02 association rejected atomically
```

## SHA-256 fingerprints

```text
d8b22dcd60f9b3b7d29b0575fd03147d544185e2459a1678905e94a8f3a93a82  crate_ai.py
1e0310b6fe3156c447dc1e13bf0438a353866e82b97511f3eaf197486047ae2d  demo.py
21700e132ed543e87d8eb92aae7ab5ec32c345cd6eaf65d9b0c74f2184d8c75e  test_crate.py
b259b26d318485bd249f92ea6f6b6b98701458b83a4426673089f3c1a0952b6a  test_receiving.py
9b9e38ed0dd977a1f6ebc728683fc81756da20b1141a72b7a37fb1c949e55863  README.md
da04b73089b60804fea546f7effe819f075965777dfa25b72f18156bdf428f66  examples/pallet.json
e65af970c8974d1d3b1cb33b85fdf401c4fdc7145466dc9111f193931a6329aa  examples/pallet-receipt.json
6920b6d56e0932b8a783ea670fadddd553dbc1670fe7fb02bb9fd24d2cc67ca3  examples/mixed-pallet-errors.json
```
