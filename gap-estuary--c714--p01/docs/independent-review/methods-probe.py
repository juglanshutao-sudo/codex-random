"""Run from a frozen Gap Estuary project root. No local project files are changed."""
import csv
import json
import subprocess
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.linalg import lstsq

def call(script, *args, success=True):
    run = subprocess.run([sys.executable, "-B", script, *map(str, args)], capture_output=True, text=True)
    assert (run.returncode == 0) == success, (run.returncode, run.stderr)
    return run

def baseline_tests(tmp):
    flat = tmp / 'constant.csv'
    flat.write_text('day,value\n' + ''.join(f'{i},0.1\n' for i in range(6)))
    run = call('diagnose.py', flat, '--out', tmp/'flat-out', success=False)
    assert 'variance' in run.stderr and not (tmp/'flat-out').exists()
    fits = []
    for offset in (0, 10**16):
        data = tmp/f'{offset}.csv'
        ys = [offset+x for x in (0,0,2,2,0,0,2,2)]
        data.write_text('day,value\n'+''.join(f'{i},{y}\n' for i,y in enumerate(ys)))
        out = tmp/f'out-{offset}'
        call('diagnose.py', data, '--pair', '.25', '.20', '--out', out)
        report = json.loads((out/'comparison.json').read_text())
        grid = list(csv.DictReader((out/'periodogram.csv').open()))
        at = lambda f: float(min(grid,key=lambda row: abs(float(row['cycles_per_day'])-f))['power'])
        points = list(csv.DictReader((out/'fits.csv').open()))
        for key,f in [('a',.25),('b',.20)]:
            power = report[f'model_{key}']['power']
            assert abs(power-at(f))<1e-12
            errs = [float(row[f'residual_{key}']) for row in points]
            assert abs(sum(x*x for x in errs)-report[f'model_{key}']['rss'])<1e-12
            assert max(abs((y-offset) - e - float(row[f'fit_{key}_minus_origin']))
                       for y,e,row in zip(ys,errs,points))<1e-12
        fits.append((at(.25),at(.20),report['model_b']['rss']))
    assert np.max(np.abs(np.array(fits[0])-fits[1]))<1e-12
    assert abs(fits[1][0]-1)<1e-12 and abs(fits[1][1]-.7193744509658758)<1e-12
    print('constant rejected; shifted and unshifted grid powers at .25/.20 and RSS(.20)',fits)

def selected_oracle():
    rows = {(int(r['trial']),float(r['truth']),float(r['sigma']),float(r['jitter'])):r
            for r in csv.DictReader(Path('evidence/study/trials.csv').open())}
    grid = np.linspace(.10,.90,321)
    max_diff = 0
    conditions = comparisons = 0
    for trial in (0,2,4,8,19,38,51,63):
        phase_stream, noise_stream, time_stream = np.random.SeedSequence([714,trial]).spawn(3)
        phase = np.random.default_rng(phase_stream).uniform(0,2*np.pi)
        noise = np.random.default_rng(noise_stream).standard_normal(33)
        off = np.random.default_rng(time_stream).uniform(-1,1,33)
        off[[0,-1]]=0
        for j in (0,.005,.25):
            t = np.arange(33)+j*off
            designs = [np.column_stack((np.ones(33),np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t))) for f in grid]
            for truth,sd in product((.730,.7271),(.45,1.2)):
                y = np.sin(2*np.pi*truth*t+phase)+sd*noise+3
                yc=y-y.mean()
                scores=[]
                for x in designs:
                    coef=lstsq(x,yc,cond=1e-12,lapack_driver='gelsd')[0]
                    rem=yc-x@coef
                    scores.append(1-rem@rem/(yc@yc))
                power = np.array(scores)
                best=grid[power>=power.max()-1e-10]
                estimate=(best.max()+best.min())/2
                if np.ptp(best)>1/32: outcome='ambiguous'
                elif abs(estimate-truth)<=1/32: outcome='hit'
                elif abs(estimate+truth-1)<=1/32: outcome='reflection'
                else: outcome='other'
                stored=rows[trial,truth,sd,j]
                assert outcome==stored['outcome']
                assert int(stored['n_best'])==len(best)
                margin = power[abs(grid-truth)<=1/32].max()-power[abs(grid-(1-truth))<=1/32].max()
                max_diff=max(max_diff, abs(power.max()-float(stored['peak_power'])),abs(margin-float(stored['band_margin'])))
                conditions+=1;comparisons+=len(grid)
    print('independent conditions',conditions,'frequency fits',comparisons,'max peak/margin discrepancy',max_diff)
    assert max_diff<1e-12

with TemporaryDirectory() as name:
    baseline_tests(Path(name))
selected_oracle()
