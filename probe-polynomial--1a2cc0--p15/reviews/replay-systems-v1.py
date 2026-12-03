"""Independently enumerate sparse forms and their evaluation signatures in GF(7)."""
import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from algebra import recover


def cli(args, source=None):
    return subprocess.run([sys.executable, '-B', str(ROOT/'probe.py'), *args], text=True,
                          input=None if source is None else json.dumps(source), capture_output=True)


def solve(data, code, state):
    call = cli(['recover', '-', '--json'], data)
    assert call.returncode == code,(call.returncode, call.stdout, call.stderr)
    result = json.loads(call.stdout)
    assert result['status'] == state, result
    return result


def evaluate(coeffs, x):
    return (coeffs[0]*x**4 + coeffs[1]*x**5 + coeffs[2]*x**6) % 7


points = (1,3,2,6)
held = (0,4,5)
catalog = {}
for coefficients in itertools.product(range(7), repeat=3):
    if coefficients.count(0) == 0:
        continue
    key = tuple(evaluate(coefficients,x) for x in points)
    assert key not in catalog
    catalog[key] = coefficients
plan = cli(['plan','--p','7','--g','3','--exponents','4','6','--max-terms','2','--holdout','0','4','5'])
assert plan.returncode == 0
sheet = json.loads(plan.stdout)
assert sheet['train'] == [[x,None] for x in points] and sheet['holdout'] == [[x,None] for x in held]
for key in itertools.product(range(7), repeat=4):
    data = sheet | {'train': [list(row) for row in zip(points,key)], 'holdout': []}
    result = recover(data)
    if key not in catalog:
        assert result['status'] == 'inconsistent_training'
        continue
    coeffs = catalog[key]
    assert result['status'] == 'training_only'
    result_terms = {t['exponent']: t['coefficient'] for t in result['terms']}
    assert tuple(result_terms.get(e,0) for e in range(4,7)) == coeffs
print('GF(7), e=4..6, t=2: 2401 signatures,',len(catalog),'exact matches,',2401-len(catalog),'rejected')
chosen = (2,0,5)
case = sheet | {'train':[[x,evaluate(chosen,x)] for x in points],
                'holdout':[[x,evaluate(chosen,x)] for x in held]}
res = solve(case,0,'checked')
assert res['characteristic_desc'] == [1,2,4] and [r['residual'] for r in res['holdout_check']] == [0,0,0]
print('first sample cancels; coefficients',res['terms'],'held out',res['holdout_check'])
wrong = case | {'holdout':[r[:] for r in case['holdout']]}
wrong['holdout'][1][1] = (wrong['holdout'][1][1] - 1) % 7
res = solve(wrong,1,'holdout_mismatch')
assert [r['residual'] for r in res['holdout_check']] == [0,6,0]
assert solve(case|{'exponents':[4,10]},1,'aliased_design')['collision']['exponents'] == [4,10]
assert solve(case|{'train':case['train'][:3]},1,'short_training')['required'] == 4
edge = {'p':2,'g':1,'exponents':[2147483647,2147483647],'max_terms':1,'train':[[1,1],[1,1]],'holdout':[[0,0]]}
assert solve(edge,0,'checked')['terms'][0]['exponent'] == 2147483647
bad = cli(['recover','-','--json'],case|{'p':21})
assert bad.returncode == 2 and 'prime' in bad.stderr
print('CLI: changed held point residual 6; alias [4,10]; 3/4 short; exponent 2147483647 over GF(2); composite exit 2')
