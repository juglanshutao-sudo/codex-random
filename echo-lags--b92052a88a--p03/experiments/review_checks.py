"""Replay the V1 reviewers' exact scale and origin challenges using both CLI paths."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import lfilter

ROOT=Path(__file__).resolve().parents[1]


def run(args,work):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',
             MPLCONFIGDIR=str(work/'mpl'),XDG_CACHE_HOME=str(work/'cache'))
    subprocess.run([sys.executable,'-B',str(ROOT/'echo_lags.py'),*args],cwd=work,
                   env=env,stdout=subprocess.DEVNULL,check=True)


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def scale_check(work,label,values,factor):
    outputs=[]
    for tag,unit in [('control',1.),('scaled',factor)]:
        config=values.copy()
        for key in ('b1','b2','noise'):
            config[key]*=unit
        cfg=work/f'{label}-{tag}.json'
        out=work/f'{label}-{tag}'
        cfg.write_text(json.dumps([config]))
        run(['study','--config',str(cfg),'--out',str(out)],work)
        assert json.loads((out/'config.json').read_text())[0]['b1']==config['b1']
        outputs.append(out)
    ref,scaled=outputs
    left,right=rows(ref/'profiles.csv'),rows(scaled/'profiles.csv')
    errors=[abs(float(l[key])-float(r[key])) for l,r in zip(left,right,strict=True)
            for key in ['sample_ccf','population_ccf'] if l[key]!='']
    assert np.isfinite(errors).all() and max(errors)<1e-12
    flags=['first_lag','second_lag','exact_hit','any_above','both_true_above']
    for l,r in zip(rows(ref/'trials.csv'),rows(scaled/'trials.csv'),strict=True):
        assert all(l[k]==r[k] for k in flags)
    results=json.loads((ref/'summary.json').read_text())[0]['results']
    return {'factor':factor,'max_abs_ccf_difference':max(errors),
            'hit_counts':{m:r['hits'] for m,r in results.items()},
            'trial_method_rows':len(rows(ref/'trials.csv'))}


def main():
    conditions=[
        ('literature',dict(name='scale control',seed=79,rho=-.65,lag1=0,lag2=3,n=128,max_lag=8,b1=1.,b2=-.65,noise=.4,calibration=39,trials=24,audit=24),1e-180),
        ('methods',dict(n=48,rho=.5,b1=1.,b2=.5,noise=.5,trials=3,calibration=19,audit=3),1e-200),
        ('reproduction',dict(name='units',b1=1.,b2=.55,noise=.5,seed=502,n=64,trials=10,calibration=19,audit=10),1e-200)]
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        result={label:scale_check(work,label,values,scale) for label,values,scale in conditions}
        rng=np.random.default_rng(6)
        x,y=[rng.integers(-2,3,40) for _ in range(2)]
        outputs=[]
        for origin in [0,5_000_000_000_000_000,10**30]:
            f=work/f'{origin}.csv'
            f.write_text('x,y\n'+''.join(f'{int(xx)+origin},{int(yy)+origin}\n' for xx,yy in zip(x,y)))
            out=work/str(origin)
            run(['inspect','--csv',str(f),'--max-lag','6','--out',str(out)],work)
            outputs.append(out)
        for out in outputs[1:]:
            for f in ('ccf.csv','observed.png'):
                assert (outputs[0]/f).read_bytes()==(out/f).read_bytes()
        result['origin_control']=json.loads((outputs[0]/'summary.json').read_text())['top_abs_lags']
        result['origins_tested']=[0,5_000_000_000_000_000,10**30]
        z=lfilter([1],[1,-.9],np.random.default_rng(79).normal(size=100000))[200:]
        result['colored_noise_variance_ratio']=np.var(z[1:]-.9*z[:-1])/np.var(z)
        assert abs(result['colored_noise_variance_ratio']-.19)<.005
        print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
