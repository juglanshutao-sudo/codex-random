"""Check both report formats, every Zambia change against the actual reference endpoints, and source pointers."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
files = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'examples/zambia').glob('*.json'))
ocid = 'ocds-23g63a01-200502'
start = json.loads((ROOT/files[0]).read_text())['releases'][0]
end = json.loads((ROOT/'tests/fixtures/zambia.expected').read_text())
absent = object()


def run(command, *opts):
    return subprocess.run([sys.executable, 'rewind.py', command, *files, '--ocid', ocid, *opts],
                          cwd=ROOT, capture_output=True, text=True, check=True).stdout


def check(actual, expected, message):
    if actual != expected:
        raise SystemExit('FAIL ' + message)
    print('PASS ' + message)


def resolve(document, path):
    for token in path.strip('/').split('/'):
        key = token.replace('~1','/').replace('~0','~')
        if isinstance(document, list):
            document = next((v for v in document if '@s:' + v['id'] == key), absent)
        elif isinstance(document, dict):
            document = document.get(key, absent)
        else:
            return absent
    return document


check(json.loads(run('snapshot')), end, 'full official Zambia compiledRelease endpoint')
opts = ['--from','2018-12-31','--to','2019-01-21','--path','/awards']
for fmt, ext in [('json','json'),('markdown','md')]:
    result = run('diff', *opts, '--format',fmt)
    check(result,(ROOT/f'examples/output/zambia-diff.{ext}').read_text(), 'byte reproduction '+fmt)
data = json.loads((ROOT/'examples/output/zambia-diff.json').read_text())
for row in data['changes']:
    a = absent if row['operation']=='add' else row['before']
    b = absent if row['operation']=='remove' else row['after']
    check((a,b), (resolve(start,row['path']),resolve(end,row['path'])), 'both independent endpoint values · '+row['path'])
    check(bool(row['interval_sources']),True,'interval reference · '+row['path'])
for rid,ref in data['sources'].items():
    file, pos = ref['source'].split('#/releases/')
    source = json.loads((ROOT/file).read_text())['releases'][int(pos)]
    check((rid,ocid,ref['date']),(source['id'],source['ocid'],source['date']),'source pointer · '+rid)
