# Nibble Ledger final independent acceptance

Reviewer `/root/review_systems`, 2026-12-02 UTC, coordinator-frozen revision `d948a1f`, CPython 3.12.14. Accepted. The two failures identified in the [V1 review](P12-systems.md) are corrected. All 12 project tests passed. Repeating the previous 527 precision/scale cases across 18 physical representations checked 9,486 fields and preserved 114,732 bytes.

## Public fixture and deliberately missing cells

I reran the real CLI chain against the two original downloaded AWS fixtures, using the source hashes as recorded in the V1 review. Output was 89,280 records, 535,680 counted comparisons and exactly 13,392,000 reconstructed bytes. Removing signed_18 from the layout of an isolated project copy now returns exit 1, listing six expected fields and five actual fields. The V1 checker returned success on that same input. I also truncated the first line of the actual ASCII oracle after its fifth packed column. The verifier returned exit 1 with “reference record 1 is missing fields”. Both diagnostics currently include a Python traceback in this developer verification script.

Reproduce from the project directory after fetching the two files using the download commands in the V1 review.

```sh
d=/tmp/r003-systems
TMPDIR="$d" python3 -B -m unittest -v
TMPDIR="$d" python3 -B verify_aws.py "$d/COBPACK.OUTFILE.txt" "$d/COBPACK.ASCII.txt"
mkdir -p "$d/fin12-missing/examples"
cp ledger.py packed.py verify_aws.py "$d/fin12-missing/"
python3 -B - <<'PY'
import json
from pathlib import Path
d=Path('/tmp/r003-systems')
v=json.loads(Path('examples/aws-layout.json').read_text())
assert v['fields'].pop()['name']=='signed_18'
(d/'fin12-missing/examples/aws-layout.json').write_text(json.dumps(v))
with (d/'COBPACK.ASCII.txt').open() as stream: line=stream.readline()
(d/'fin12-oracle-cut.txt').write_text('|'.join(line.split('|')[:14])+'\n')
PY
TMPDIR="$d" python3 -B "$d/fin12-missing/verify_aws.py" "$d/COBPACK.OUTFILE.txt" "$d/COBPACK.ASCII.txt"
TMPDIR="$d" python3 -B verify_aws.py "$d/COBPACK.OUTFILE.txt" "$d/fin12-oracle-cut.txt"
```

## Streamed audit and spreadsheet reopening

A BOM-prefixed exported CSV recreated the exact original binary. The provided damaged sample returned 1 and matched the published JSONL byte for byte. I concatenated 1,080 independently mutated three-record samples and added a seven-byte partial record. Test expectations used the raw field offsets, decimal digit and sign validity rules. The report covered all 3,240 complete records and all 282 invalid fields at the expected record, byte and half-byte positions. It identified the partial record as number 3,241 and reported the first missing byte. A missing input returned code 2 and retained the previous report. Empty and clean files returned 0. The 798 physically legal single-nibble edits remain indistinguishable from intentional data at this validation layer.

```text
cd6cfce6b86d8c65a65f341ec226a2f5a2d3af1c6fd8477f4eee4d2b7944588d  ledger.py
65f8af9f5f35fa829423d2ea2d89bc20405eb880eadb82669c02ec49f4bc585e  packed.py
39c9cfeb3771395e36c0d15935fb421916e4587a0092d43c312f2a5a6b2bba0c  verify_aws.py
ac4018776ba80df076061af657b895f8085523262fc9ec6d7b4bbec347d814cf  examples/damage.jsonl
```

Run this independent probe in the same directory.

```python
from pathlib import Path
import json,subprocess,sys
d=Path('/tmp/r003-systems')
base=Path('examples/ledger.bin').read_bytes()
def cli(*args):
    return subprocess.run([sys.executable,'-B','ledger.py',*args],capture_output=True)
r=cli('audit','examples/layout.json','examples/damaged.bin',d/'fin12-example.jsonl')
assert r.returncode==1 and (d/'fin12-example.jsonl').read_bytes()==Path('examples/damage.jsonl').read_bytes()
csv=d/'fin12-bom.csv'; csv.write_bytes(b'\xef\xbb\xbf'+Path('examples/ledger.csv').read_bytes())
r=cli('encode','examples/layout.json',csv,d/'fin12-bom.bin')
assert r.returncode==0 and (d/'fin12-bom.bin').read_bytes()==base
data=bytearray(); exp=[]; start=0
for i in range(len(base)*2):
    b,low=divmod(i,2); shift=(1-low)*4; j=b%12
    for n in range(16):
        if n==(base[b]>>shift)&15: continue
        test=bytearray(base); test[b]=(test[b]&~(15<<shift))|(n<<shift)
        name='amount' if 3<=j<6 else 'units' if 8<=j<11 else None
        if name:
            local=(j-(3 if name=='amount' else 8))*2+low
            valid=(n<10 if local<5 else n>=10) if name=='amount' else (n==0 if local==0 else n==15 if local==5 else n<10)
            if not valid:
                exp.append((start//12+b//12+1,name,start+b,'low' if low else 'high'))
        data.extend(test); start+=len(test)
data.extend(b'1234567')
source=d/'fin12-alterations.bin'; source.write_bytes(data); target=d/'fin12-audit.jsonl'
r=cli('audit','examples/layout.json',source,target); events=list(map(json.loads,target.read_text().splitlines()))
assert r.returncode==1 and [(e['record'],e['field'],e['byte'],e['half']) for e in events[:-2]]==exp
assert events[-2]==dict(kind='truncated',record=3241,bytes_present=7,first_missing_offset=len(data))
assert events[-1]==dict(kind='summary',complete_records=3240,bad_records=282,bad_fields=282,trailing_bytes=7)
old=target.read_bytes()
assert cli('audit','examples/layout.json',d/'no-file',target).returncode==2 and target.read_bytes()==old
for i in (b'',base):
    source.write_bytes(i)
    assert cli('audit','examples/layout.json',source,target).returncode==0
    assert json.loads(target.read_text())['complete_records']==len(i)//12
print('BOM bytes, damaged fixture, all 1080 substitutions, 3240 complete records, 282 diagnostics, 7 trailing bytes, and empty/clean/failed-input ownership passed')
```
