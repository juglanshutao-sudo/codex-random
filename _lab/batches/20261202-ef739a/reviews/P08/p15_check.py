"""Run with the extracted Folio DSC project path as argument."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])


def check(raw):
    proc = subprocess.run([sys.executable, str(root/'folio_dsc.py'), '-', '--json'],
                          input=raw, capture_output=True)
    return proc.returncode, json.loads(proc.stdout)


for name in ('poppler.ps', 'marked.ps'):
    raw = (root / 'examples' / name).read_bytes()
    code, report = check(raw)
    keys = [raw[p['start']:p['end']].splitlines()[0] for p in report['pages']]
    assert code == 0 and keys == [b'%%Page: 1 1', b'%%Page: 2 2', b'%%Page: 3 3']
    print(name, keys)
    for b in report['blocks']:
        print(b['kind'], b['unit'], b['count'], repr(raw[b['payload_start']:b['payload_end']]))
header = b'%!PS-Adobe-3.0\n%%Pages: 1\n%%Page: cover 1\n'
for name, body in [
    ('mismatched closer', b'%%BeginDocument: illustration\n%%EndFile\n'),
    ('orphaned data end at top', b'%%EndData\n'),
    ('orphaned data end in document', b'%%BeginDocument: illustration\n%%EndData\n%%EndDocument\n'),
]:
    code, doc = check(header + body + b'%%EOF\n')
    print(name, 'exit', code, 'complete', doc['complete'],
          [(d['code'],d['offset']) for d in doc['diagnostics']], 'page end', doc['pages'][0]['end'])
