# Nibble Ledger independent V1 acceptance review

Reviewer `/root/review_systems`, 2026-12-02 UTC, CPython 3.12.14. I reviewed the converter, packed representation, AWS checker and layout, README, tests and examples. Both binary outputs matched their examples. The AWS numerical comparison passed on its original six-field layout. An omission in that layout can make the verifier overstate the number of fields tested.

## Reproduction

Commands ran in `nibble-ledger--003c--p12`. The full online verifier validates both upstream Git blob IDs before running the CLI. The test files are synthetic AWS data.

```sh
d=/tmp/r003-systems
mkdir -p "$d"
python3 -B -m unittest -v
python3 -B ledger.py decode examples/layout.json examples/ledger.bin "$d/orig.csv"
cmp examples/ledger.csv "$d/orig.csv"
python3 -B ledger.py encode examples/layout.json "$d/orig.csv" "$d/orig.bin"
cmp examples/ledger.bin "$d/orig.bin"
python3 -B ledger.py encode examples/layout.json examples/edited.csv "$d/edited.bin"
cmp examples/edited.bin "$d/edited.bin"
python3 -B ledger.py decode examples/layout.json "$d/edited.bin" "$d/edited.csv"
TMPDIR="$d" python3 -B verify_aws.py
```

All ten tests passed. The edited records reopened with amounts −17.09, −7.25 and −0.01. The second packed amount retained B. The unmodified AWS layout produced 89,280 records, 535,680 numeric matches and an exact 13,392,000-byte rebuild. IBM Enterprise COBOL 6.4 Table 6, printed page 51, independently gives 01 23 4C, 01 23 4D, 01 23 4F for four-digit signed positive, signed negative and unsigned 1234. The constants in test_packed match. The linked data establish interoperability for these documented fixed layouts and signed representations. [IBM manual](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf) · [Pinned AWS data](https://github.com/aws-samples/mainframe-data-utilities/tree/5fc427629e51b87d4c6310860cac6f93c0eb756c/sample-data)

```text
c9a23040b34849232272bbeb207a7bc9aa5fd0492d4c777d9bc581613cff0bcb  ledger.py
65f8af9f5f35fa829423d2ea2d89bc20405eb880eadb82669c02ec49f4bc585e  packed.py
af7be7365b2b7a3a29cf84fd92938dc12d84315a770b2a237d7772909fdb24de  verify_aws.py
128e62fe480c4595f19dc971efd927d2ba43cf35f5c813279bd8d3842ad77d9e  examples/aws-layout.json
dc256dc1bacf9070944f01b221a966d70274d4cc657acc68068ec8f37332d1b0  examples/ledger.bin
c7847a6ec3e473bbf0baab13f6ad2ba96fe169c31e81dcda69ef63dff65868ea  examples/edited.bin
78e29979ae6b77d949d59462c682b95bd9873af185ca3843672039be52965d6d  AWS COBPACK.ASCII.txt
1432b85f5878e036e6bebb2e5361ea5f5c74038e5d65c10c6b2b156a08e92d9f  AWS COBPACK.OUTFILE.txt
b821f73d99019fbef4e64624860e4402b8a594e5d56b5aff6dd2095b48314e62  IBM igy6pg40.pdf
```

## Acceptance findings

1. **The numerical checker silently omits a missing trailing field.** In an isolated copy I removed signed_18 from the layout. The checker again printed `535680 packed values agree numerically` and exited 0. Five checked columns over 89,280 rows gives 446,400 comparisons. Keeping record_hex guarantees reconstruction even if a field is omitted. Validate six distinct expected field names, compare by name to declared reference positions, and count actual comparisons. The original V1 six-field run above is accurate.
2. **A common UTF-8 spreadsheet export fails to reopen.** I prepended EF BB BF to examples/ledger.csv and encoded it. The converter returned code 2 with “invalid CSV header” and preserved an existing destination. The BOM becomes part of the first field name. Reading CSV as utf-8-sig would preserve the unmarked path as well. With an unterminated quoted field, the CLI returned 2 and “unexpected end of data” and likewise kept the old file.
3. **The codec checks physical syntax, with a measurable limit as a corruption detector.** Enumerating all 1,080 single-nibble replacements of the 36-byte example rejected 282 at the exact corrupted byte and half. Of the 798 accepted, 540 touched opaque bytes and 258 produced another valid declared representation. Reconciliation remains necessary when valid digits or historical signs change.

Reproduce the first finding with V1 by modifying only a temporary copy.

```sh
d=/tmp/r003-systems
mkdir -p "$d/layoutcopy/examples"
python3 -B - <<'PY'
from pathlib import Path
from verify_aws import download, SOURCES
for name in SOURCES:
    download(Path('/tmp/r003-systems')/name)
PY
cp ledger.py packed.py verify_aws.py "$d/layoutcopy/"
python3 -B - <<'PY'
import json
from pathlib import Path
p=Path('examples/aws-layout.json')
v=json.loads(p.read_text())
assert v['fields'].pop()['name']=='signed_18'
(Path('/tmp/r003-systems/layoutcopy')/p).write_text(json.dumps(v))
PY
TMPDIR="$d" python3 -B "$d/layoutcopy/verify_aws.py" "$d/COBPACK.OUTFILE.txt" "$d/COBPACK.ASCII.txt"
```

## Independent representational oracle

The following standalone probe runs from the project directory. It builds physically packed fields directly from digit strings, retains an E1 gap after each field, and compares each emitted decimal against an independently constructed expectation. All 527 pairs of precision 1–31 and scale 0–precision passed with six host signs on zero, all nines and a patterned magnitude. The 9,486 checked fields and 114,732 bytes also survived decode, encode and reopening in fresh processes. The second half enumerates the single-nibble changes above.

```python
from pathlib import Path
import csv, json, subprocess, sys
from collections import Counter
from io import BytesIO, StringIO
p=Path.cwd()
sys.path.insert(0,str(p))
from ledger import decode, read_layout
t=Path('/tmp/r003-systems')
fields=[]
offset=0
for precision in range(1,32):
    for scale in range(precision+1):
        fields.append(dict(name=f'f{precision}_{scale}',offset=offset,precision=precision,scale=scale,signs="host"))
        offset+=precision//2+2
schema=t/'wide.json'
schema.write_text(json.dumps({'record_length':offset,'fields':fields}))
records=[]; expected=[]
for index in range(18):
    raw=bytearray([0xe1])*offset; row=[]
    sign='ABCDEF'[index%6]
    for f in fields:
        prec=f['precision']; scale=f['scale']; start=f['offset']
        digits=['0'*prec,'9'*prec,('1234567890'*4)[:prec]][index//6]
        word=('0' if prec%2==0 else '')+digits+sign
        segment=bytes.fromhex(word)
        raw[start:start+len(segment)]=segment
        value=('-' if sign in 'BD' else '')+(str(int(digits[:prec-scale] or '0')))+(('.'+digits[-scale:]) if scale else '')
        row.append(value)
    expected.append(row); records.append(raw)
binary=t/'wide.bin'; binary.write_bytes(b''.join(records))
for args in [('decode',schema,binary,t/'wide.csv'),('encode',schema,t/'wide.csv',t/'wide-restored.bin')]:
    subprocess.run([sys.executable,'-B',p/'ledger.py',*args],check=True)
with (t/'wide.csv').open() as csvfile:
    assert [row[2:] for row in list(csv.reader(csvfile))[1:]]==expected
assert binary.read_bytes()==(t/'wide-restored.bin').read_bytes()
print('wide',len(fields),'fields x',len(records),'rows, length',len(binary.read_bytes()))
fixture=(p/'examples/ledger.bin').read_bytes(); layout=read_layout(p/'examples/layout.json')
counts=Counter()
for n in range(len(fixture)*2):
    i,low=divmod(n,2); shift=4*(1-low)
    for new in range(16):
        if (fixture[i]>>shift)&15==new: continue
        modified=bytearray(fixture); modified[i]=(modified[i]&~(15<<shift))|(new<<shift)
        try: decode(layout,BytesIO(modified),StringIO())
        except ValueError as err:
            assert f'byte {i} '+('low' if low else 'high') in str(err)
            counts['rejected']+=1
        else:
            counts['valid field' if 3<=i%12<6 or 8<=i%12<11 else 'opaque gap']+=1
print('all single nibble changes',dict(counts))
 ```
