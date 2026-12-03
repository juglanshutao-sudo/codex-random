"""Build the certificate from a chosen polynomial without invoking the solver."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(*args, data=None):
    return subprocess.run([sys.executable,'-B',str(ROOT/'probe.py'),*args],
                          input=None if data is None else json.dumps(data),
                          capture_output=True,text=True)


def account(x):
    y = (3*x+4*x*x)%5
    return dict(x=x,observed=y,predicted=y,residual=0)


plan = ('plan','--p','5','--g','4','--exponents','1','2','--max-terms','2','--holdout-count')
ok = run(*plan,'3')
assert ok.returncode == 0
sheet = json.loads(ok.stdout)
assert sheet['holdout'] == [[0,None],[2,None],[3,None]]
assert sheet['train'] == [[1,None],[4,None],[1,None],[4,None]]
no = run(*plan,'4')
assert no.returncode == 1 and no.stdout == '' and 'only 3' in no.stderr
print('GF(5), order 2: four training rows / two coordinates; fresh points 0,2,3; fourth refused, empty stdout')
for key in ('train','holdout'):
    for row in sheet[key]:
        row[1] = account(row[0])['observed']
proof = dict(model=dict(p=5,g=4,exponents=[1,2],max_terms=2,order=2),
             training_count=4,holdout_count=3,distinct_training_points=2,fresh_field_points=0,
             characteristic_desc=[1,0,4],linear_complexity=2,
             terms=[dict(exponent=1,coefficient=3,root=4),dict(exponent=2,coefficient=4,root=1)],
             train_check=[account(x) for x,_ in sheet['train']],
             holdout_check=[account(x) for x,_ in sheet['holdout']],status='checked')

with TemporaryDirectory() as tmp:
    original = Path(tmp)/'original.json'
    def check(observations, candidate, code, status):
        original.write_text(json.dumps(observations))
        p = run('check',str(original),'-','--json',data=candidate)
        assert p.returncode == code,(p.returncode,p.stderr,p.stdout)
        out = json.loads(p.stdout)
        assert out['status'] == status,out
        return out
    valid = check(sheet,proof,0,'valid_certificate')
    assert valid['verified_training'] == 4 and valid['verified_holdout'] == 3
    print('handwritten report for 3x + 4x^2 and characteristic [1,0,4]:',valid)
    for field, index, key, value in [('terms',1,'root',4),('terms',0,'coefficient',2),
                                      ('holdout_check',1,'residual',1),('train_check',0,'observed',True)]:
        changed = deepcopy(proof)
        changed[field][index][key] = value
        result = check(sheet,changed,1,'invalid_certificate')
        assert result.get('reason')
        print(field,index,key,'=>',result['reason'])
    mismatch = deepcopy(sheet)
    mismatch['holdout'][1][1] = 3
    stale = check(mismatch,proof,1,'invalid_certificate')
    print('changed original evidence, untouched report:',stale['reason'])
    changed = deepcopy(proof)
    changed['holdout_check'][1].update(observed=3,residual=1)
    changed['status']='holdout_mismatch'
    result = check(mismatch,changed,0,'valid_certificate')
    assert result['candidate_status'] == 'holdout_mismatch' and result['failed_holdout_rows'] == [1]
    print('honest mismatch report',result)
    train = proof | dict(holdout_count=0,fresh_field_points=3,holdout_check=[],status='training_only')
    assert check(sheet|{'holdout':[]},train,0,'valid_certificate')['candidate_status'] == 'training_only'
    assert check(sheet|{'holdout':[]}, train|{'status':'checked'},1,'invalid_certificate')['reason']
    assert check(sheet,{'status':'short_training'},1,'unsupported_certificate')['reason']
    print('training_only accepted with zero holdout, relabel rejected; no-candidate status unsupported')
    contradiction = deepcopy(sheet)
    contradiction['train'][2][1] = 3
    bad = run('recover','-','--json',data=contradiction)
    assert bad.returncode == 1 and json.loads(bad.stdout)['conflicting_rows'] == [0,2]
    print('contradictory repeat x=1: rows 0 and 2')
