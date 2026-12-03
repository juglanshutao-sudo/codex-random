"""Independent CLI checks on name resolution, coordinates, and reader boundaries."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'reviews/systems-v1.scm').read_text()


def inspect(code, exit_code=0, extra=()):
    proc = subprocess.run([sys.executable, '-B', str(ROOT / 'cli.py'), '-', '--json', *extra],
                          input=code, capture_output=True, text=True)
    assert proc.returncode == exit_code, (proc.returncode, proc.stderr)
    return json.loads(proc.stdout)


safe, copied = inspect(source)
assert [safe['value'], copied['value']] == [25, 76]
assert [c['macro'] for c in safe['calls']] == ['m2','m1','m2','m1']
assert [c['macro'] for c in copied['calls']] == ['m2','m3','m2','m3']
assert [r['binding'] for r in safe['references']] == ['v2','v1','v3','v2','v1','v4']
assert [r['via'] for r in safe['references'][::3]] == [['e2.x','e1.a'],['e4.x','e3.a']]
assert [safe['bindings'][v]['at'] for v in ('v3','v4')] == ['3:27','3:27']
assert [safe['bindings'][v]['origin'] for v in ('v3','v4')] == ['e1','e3']
print('hand evaluation: hygienic (7+2+3)+(8+2+3)=25; naive (3*10+3)+(4*10+3)=76')
print('bindings', [r['binding'] for r in safe['references']], 'source at', [r['at'] for r in safe['references']])
renamed = source.replace('((stamp 7))','((stock 7))').replace('(mix stamp)','(mix stock)').replace('(+ stamp 1)','(+ stock 1)')
assert [r['value'] for r in inspect(renamed)] == [25,156]
assert [r['value'] for r in inspect('(let ((q 4)) (macro (q) 3 (+ q (q))))')] == [7,7]
assert [r['value'] for r in inspect('(macro (drop p) 9 (drop (miss 2)))')] == [9,9]
for expr, error in [
    ('(macro (drop p) 9 (drop (+ 2)))','arity'),
    ('(macro (m) hidden (let ((other 1)) (m)))','unbound'),
    ('(let ((q 1) (p q)) p)','unbound'),
    ('1' * 129,'integer-limit'),
]:
    out = inspect(expr, 2)
    assert all(r['error']['code'] == error and r['error']['at'] for r in out)
    print(error, out[0]['error']['at'])
assert inspect('1' * 128)[0]['value'] == int('1' * 128)
print('caller rename: 25/156; split namespaces: 7/7; discarded unresolved call: 9/9; 128/129 digits checked')
