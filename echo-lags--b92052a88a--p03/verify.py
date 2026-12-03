"""Run numerical, archived-result, CSV-input and end-to-end checks offline."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.stats import chi2, pearsonr

from model import Condition, estimate, filter_check, population


ROOT=Path(__file__).resolve().parent


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def cmd(args,env,expected=0):
    proc=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=ROOT,env=env,
                        text=True,capture_output=True,timeout=180)
    assert proc.returncode==expected,proc.stderr
    return proc


def numerical():
    rng=np.random.default_rng(903)
    x=rng.normal(size=128)
    y=np.empty_like(x)
    y[:5]=0
    y[5:]=-2*x[:-5]
    fit,cc=estimate(x,y,10,.4)
    assert cc['raw'].argmin()==5 and abs(cc['raw'][5]+1)<1e-12
    for a,m in [(0,'raw'),(.4,'oracle'),(fit,'fitted')]:
        for k,v in enumerate(cc[m]):
            t=np.arange(11,len(x))
            u=x[t-k]-a*x[t-k-1]
            w=y[t]-a*y[t-1]
            assert abs(pearsonr(u,w).statistic-v)<2e-12
    other=estimate(x*3+2,y*2-4,10,.4)[1]
    assert all(np.allclose(other[m],v) for m,v in cc.items())
    c=Condition(b2=-.55,rho=-.7)
    white=population(c,c.rho)
    assert np.count_nonzero(white)==2 and white[4]>0 and white[6]<0
    assert abs(white[6]/white[4]+.55)<1e-12
    print('PASS: signed one-delay fixture, 33 independent correlations, affine invariance and oracle identity')


def diagnostics():
    x=np.random.default_rng(71).normal(size=91)
    fit=.4
    diag,acf=filter_check(x,fit)
    z=x[1:]-fit*x[:-1]
    centered=z-z.mean()
    expected=np.correlate(centered,centered,mode='full')[len(z)-1:]
    ref=expected[1:11]/expected[0]
    np.testing.assert_allclose(acf['fitted'],ref,atol=1e-13)
    q=sum(len(z)*(len(z)+2)*r*r/(len(z)-k) for k,r in enumerate(ref,1))
    assert abs(diag['ljung_box']['fitted']['p_approx']-chi2.sf(q,9))<1e-13
    for data,slope in [(x[:10],.4),(x,1.05)]:
        zero=filter_check(data,slope)[0]['ljung_box']['fitted']
        assert zero['p_approx'] is None and zero['unavailable_reason']
    print('PASS: independent residual ACF and adjusted Ljung–Box reference, short/nonstationary bounds')


def ledger():
    archived=ROOT/'results/study'
    summary=json.loads((archived/'summary.json').read_text())
    rows=read_csv(archived/'trials.csv')
    assert len(rows)==13185
    for s in summary:
        c=s['condition']
        for m,r in s['results'].items():
            selection=[v for v in rows if v['condition']==c['name'] and v['method']==m]
            split={p:[v for v in selection if v['partition']==p]
                   for p in ('calibration','null_audit','signal')}
            for p,expected in [('calibration','calibration'),('null_audit','audit'),('signal','trials')]:
                assert set(int(v['trial']) for v in split[p])==set(range(c[expected]))
            threshold=sorted(abs(float(v['first_ccf'])) for v in split['calibration'])[
                math.ceil(.95*(c['calibration']+1))-1]
            assert threshold==r['threshold']
            assert sum(abs(float(v['first_ccf']))>threshold for v in split['null_audit'])==r['false_alarms']
            truth={c['lag1'],c['lag2']}
            hits=[v for v in split['signal'] if {int(v['first_lag']),int(v['second_lag'])}==truth]
            assert len(hits)==r['hits']
            assert sum(abs(float(v['second_ccf']))>threshold for v in hits)==r['detected']
    print('PASS: recomputed all 15 familywise thresholds, held-out alarms and recovery totals from 13,185 records')


def main():
    numerical()
    diagnostics()
    ledger()
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MPLCONFIGDIR=str(tmp/'mpl'),
                 XDG_CACHE_HOME=str(tmp/'cache'),PYTHONDONTWRITEBYTECODE='1')
        review=cmd(['experiments/review_checks.py'],env)
        assert json.loads(review.stdout)==json.loads((ROOT/'results/v2-review-checks.json').read_text())
        print('PASS: all three V1 reviewer unit controls and three integer origins through public CLI paths')
        bench=cmd(['experiments/diagnostic_benchmark.py'],env)
        assert bench.stdout==(ROOT/'results/v3-filter-benchmark.csv').read_text()
        flags=read_csv(ROOT/'results/v3-filter-benchmark.csv')
        assert [sum(int(v['flag_05']) for v in flags if v['model']==m) for m in ['AR1','AR2']]==[5,196]
        print('PASS: replayed 400 input-filter diagnostic trials and per-model flag counts')
        p=cmd(['experiments/pilot.py'],env)
        assert p.stdout==(ROOT/'results/v0-pilot.csv').read_text()
        pilot=read_csv(ROOT/'results/v0-pilot.csv')
        for m in ['raw','oracle']:
            assert max(abs(float(v[m+'_observed'])-float(v[m+'_population'])) for v in pilot)<.007
        print('PASS: exact seeded pilot replay, all 26 sample-vs-population differences < 0.007')
        cmd(['echo_lags.py','study','--config','results/study/config.json','--out',tmp/'rerun'],env)
        for name in ['summary.json','trials.csv','profiles.csv']:
            assert (tmp/'rerun'/name).read_bytes()==(ROOT/'results/study'/name).read_bytes(),name
        print('PASS: full five-condition study reproduces every saved trial, threshold and lag profile')
        river=cmd(['echo_lags.py','inspect','--csv','examples/delaware.csv','--max-lag','8','--out',tmp/'river'],env)
        assert 'Q(10) = 16.554, df = 9, approx. p = 0.05617' in river.stdout
        # The reviewer's nine-lag counterfactual crosses the 5% cutoff.
        acf=[float(v['fitted_input_residual_acf']) for v in read_csv(tmp/'river/input_acf.csv')]
        for lags,want_q,want_p in [(9,16.0261178889,.0420078),(10,16.5544514307,.0561679)]:
            q=sum(90*92*r*r/(90-k) for k,r in enumerate(acf[:lags],1))
            assert abs(q-want_q)<1e-9 and abs(chi2.sf(q,lags-1)-want_p)<1e-7
        for n,lags,df in [(31,6,5),(40,7,6)]:
            short=tmp/f'short-{n}.csv'
            np.savetxt(short,np.random.default_rng(202).normal(size=(n,2)),delimiter=',',
                       header='x,y',comments='')
            label=cmd(['echo_lags.py','inspect','--csv',short,'--out',tmp/f'short-{n}'],env).stdout
            assert f'Q({lags})' in label and f'df = {df}' in label
        assert all(v['lags']=='10' and v['df']=='9' for v in flags)
        print('PASS: CLI distinguishes Ljung–Box lag order (10, 7, 6) and residual df (9, 6, 5), including the nine-lag counterfactual')
        for name in ['summary.json','ccf.csv','input_acf.csv']:
            assert (tmp/'river'/name).read_bytes()==(ROOT/'results/river'/name).read_bytes()
        assert (tmp/'river/observed.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        assert len(read_csv(ROOT/'examples/delaware.csv'))==91
        print('PASS: observed 91-pair gauge sample, 82 common anchors and regenerated figure')
        bad=tmp/'bad.csv'
        bad.write_text('x,y\n'+'1,0\n'*32)
        err=cmd(['echo_lags.py','inspect','--csv',bad,'--out',tmp/'bad'],env,2)
        assert 'constant' in err.stderr and not (tmp/'bad').exists()
        bad.write_text('date,x,y\n'+'2001-01-01,1,2\n'*32)
        err=cmd(['echo_lags.py','inspect','--csv',bad,'--out',tmp/'bad'],env,2)
        assert 'constant interval' in err.stderr
        err=cmd(['echo_lags.py','inspect','--csv',bad,'--out',tmp/'river'],env,2)
        assert 'already exists' in err.stderr
        invalid=tmp/'bad.json'
        invalid.write_text('[{"rho":1}]')
        err=cmd(['echo_lags.py','study','--config',invalid,'--out',tmp/'bad'],env,2)
        assert '|rho| < 1' in err.stderr
        print('PASS: constant input, irregular date, invalid AR parameter and existing-output rejection')


if __name__=='__main__':
    main()
