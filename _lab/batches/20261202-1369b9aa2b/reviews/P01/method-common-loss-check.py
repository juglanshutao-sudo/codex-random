"""Exercise public numerical loss reports on a major common carrier."""
import csv
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as temp:
    directory = Path(temp)
    config = directory/'bench.json'
    raw = directory/'raw.csv'
    config.write_text(json.dumps({'seed':47,'repeats':400,'lengths':[96],
                                  'sigma':[1e-5]*3,'scenarios':{'common_all':[1e6]*3}}))
    result = json.loads(subprocess.check_output(
        [sys.executable,'-B','run.py',str(config),'--json','--raw',str(raw)]))
    clock = result['results'][0]['clocks']['A']
    with raw.open() as f:
        values = []
        for row in csv.DictReader(f):
            if row['clock']=='A':
                hat,base,truth = (float(row[k]) for k in ['hat','baseline','true_variance'])
                values.append((hat-base)*(hat+base-2*truth))
    mu,se=statistics.mean(values),statistics.stdev(values)/math.sqrt(len(values))
    n=96
    s,load=1e-5,1e6
    analytic=2*(s*load)**2 - s**4*(1+3/(n-1))
    print('stable population comparison',analytic)
    print('same raw paired loss mean, SE and 95% interval',mu,se,[mu-1.96*se,mu+1.96*se])
    print('run.py JSON MC delta and 95% interval',clock['loss_delta'],clock['loss_delta_ci95'])
    print(subprocess.check_output([sys.executable,'-B','run.py',str(config)],text=True).splitlines()[2])
    plan=directory/'plan.json'
    plan.write_text(json.dumps({'bench':'bench.json','sigma_B':[1e-5,2e-5],'n':n,
                                'scenarios':['common_all']}))
    case=json.loads(subprocess.check_output([sys.executable,'-B','sensitivity.py',str(plan),'--json']))
    c=case['results'][0]['cells'][0]
    print('sensitivity.py B analytic and paired delta',c['analytic_delta'],c['paired_delta'])
    assert math.isclose(clock['loss_delta'],mu,rel_tol=1e-10)
    assert math.isclose(c['analytic_delta'],analytic,rel_tol=1e-10)
    assert math.isclose(c['paired_delta'],mu,rel_tol=1e-10)
