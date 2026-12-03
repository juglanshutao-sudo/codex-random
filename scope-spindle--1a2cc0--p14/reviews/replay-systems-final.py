"""Independent CLI routing and diagnostic checks, including same-target / changed-route."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def inspect(source, pos, code):
    p = subprocess.run([sys.executable,'-B',str(ROOT/'cli.py'),'-','--explain',pos,'--json'],
                       input=source,text=True,capture_output=True)
    assert p.returncode == code,(pos,p.stderr)
    return json.loads(p.stdout)


source = (ROOT/'reviews/systems-final-route.scm').read_text()
row = inspect(source,'4:26',0)
assert row['status'] == 'different'
for mode, definition, formal in zip(row['modes'],('1:9','3:13'),('1:11','3:15')):
    r = mode['rows'][0]
    assert mode['value'] == 3 and r['target']['at'] == '4:14'
    assert r['calls'][-1]['definition_at'] == definition
    assert r['route_steps'][0]['formal_at'] == formal
print('4:26 now different: both results 3, both targets 4:14; macro defs 1:9 / 3:13, parameter declarations 1:11 / 3:15')

original = (ROOT/'reviews/systems-v1.scm').read_text()
for pos in ('3:50','3:43','3:47','6:19'):
    result = inspect(original,pos,0)
    rows = [m['rows'] for m in result['modes']]
    asked = [[r['target']['at'] for r in rs] for rs in rows]
    assert asked == {'3:50':[['3:27','3:27'],['3:27','3:27']],
                     '3:43':[['2:11','2:11'],['4:15','4:15']],
                     '3:47':[['6:19','6:31'],['6:19','6:31']],
                     '6:19':[['5:16'],['3:27']]}[pos]
    if pos == '3:50':
        assert result['status'] == 'same'
        assert [[r['target']['origin'] for r in rs] for rs in rows] == [['e1','e3']]*2
    print(pos,result['status'],asked)
for name,position,code in [('unbound','2:21','unbound'),('overflow','2:21','integer-limit')]:
    out = inspect((ROOT/f'examples/{name}.scm').read_text(),position,2)
    found = out['modes'][0]['rows'][0]
    assert found['kind'] == 'error' and found['code'] == code
    if name == 'overflow':
        assert [c['name'] for c in found['calls']] == ['report','amplify']
    else:
        assert out['modes'][1]['rows'][0]['kind'] == 'read'
    print(name,code,found['at'],[c['name'] for c in found['calls']])
assert inspect(original,'1:1',1)['status'] == 'no-match'
