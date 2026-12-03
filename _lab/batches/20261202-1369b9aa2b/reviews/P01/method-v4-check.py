"""Independent exact covariance matrices, original loss formula and crossover roots."""
import csv
import json
import math
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def close(observed, expected):
    expected = float(expected)
    assert math.isclose(observed, expected, rel_tol=3e-13, abs_tol=2e-317), (observed, expected)


def moments(variances, loading, n, pivot, ref):
    S = [[(variances[i] if i==j else 0) + F(loading[i])*F(loading[j])
          for j in range(3)] for i in range(3)]
    other = 3-pivot-ref
    u,v = [tuple(int(i==pivot)-int(i==k) for i in range(3)) for k in (ref,other)]
    def bilinear(a,b):
        return sum(x*y*S[i][j] for i,x in enumerate(a) for j,y in enumerate(b))
    p,q,h = bilinear(u,u),bilinear(v,v),bilinear(u,v)
    t = S[pivot][pivot]
    vh,vb = (p*q+h*h)/(n-1),2*p*p/(n-1)
    mh,mb = vh+(h-t)**2, vb+(p-t)**2
    return dict(truth=t,hat_expectation=h,base_expectation=p,hat_mse=mh,base_mse=mb,loss_delta=mh-mb)


def paired(row, target, hat, baseline, column):
    h,b = (F(float(row[k])) for k in (hat,baseline))
    diff = (h-target)**2 - (b-target)**2
    close(float(row[column]),diff)
    return float(diff)


def verify_stats(values, result, est, sekey, cikey):
    delta = statistics.mean(values)
    se = statistics.stdev(values)/math.sqrt(len(values))
    for got,want in zip([result[est],result[sekey],*result[cikey]],
                         [delta,se,delta-1.96*se,delta+1.96*se]):
        close(got,want)


def core(config, report, raw):
    cfg = read(config)
    var = [F(s)**2 for s in cfg['sigma']]
    cells = defaultdict(list)
    errors = defaultdict(list)
    with open(raw) as f:
        for row in csv.DictReader(f):
            key = row['scenario'],int(row['n']),row['clock']
            i = 'ABC'.index(key[-1])
            target = var[i]+F(cfg['scenarios'][key[0]][i])**2
            close(float(row['truth_residual']),target-F(float(row['true_variance'])))
            cells[key].append(paired(row,target,'hat','baseline','paired_loss_delta'))
            for field, stat in [('hat','hat'),('baseline','base')]:
                value=F(float(row[field]))
                errors[key,stat].append((value-target,value<0,float(value)))
    for group in read(report)['results']:
        name,n=group['scenario'],group['n']
        for clock,item in group['clocks'].items():
            i='ABC'.index(clock)
            analytic=moments(var,cfg['scenarios'][name],n,i,(i+1)%3)
            for k,v in analytic.items():
                close(item['analytic'][k],v)
            verify_stats(cells[name,n,clock],item,'loss_delta','loss_delta_se','loss_delta_ci95')
            for stat in ['hat','base']:
                errs,negative,est=zip(*errors[(name,n,clock),stat])
                vals={'bias':statistics.mean(errs),'mse':statistics.mean(x*x for x in errs),
                      'negative_fraction':statistics.mean(negative),
                      'mean_se':statistics.stdev(est)/math.sqrt(len(est))}
                for k,val in vals.items():
                    close(item[stat][k],val)
    print('core',Path(config).name,'analytical cells',len(cells),'individual signed losses',sum(map(len,cells.values())))


def real_positive_roots(poly_function):
    # Delta is quadratic in x = variance of clock B, since the covariance matrix is affine in x.
    at0,at1,at2 = [poly_function(x) for x in (0,1,2)]
    a=(at2-2*at1+at0)/2
    b=at1-at0-a
    def dec(x):
        return Decimal(x.numerator)/Decimal(x.denominator)
    with localcontext() as ctx:
        ctx.prec = 700
        if not a:
            roots = [dec(-at0/b)] if b else []
        else:
            disc=b*b-4*a*at0
            roots=[] if disc<0 else [(dec(-b)+sign*dec(disc).sqrt())/(2*dec(a)) for sign in (-1,1)]
        return sorted({float(x.sqrt()) for x in roots if x>=0})


def sensitivity(plan_path, summary, raw):
    plan=read(plan_path)
    cfg=read(Path(plan_path).parent/plan['bench'])
    item=read(summary)
    sig=cfg['sigma']
    vs=[F(s)**2 for s in sig]
    cells=defaultdict(list)
    with open(raw) as f:
        for row in csv.DictReader(f):
            name,b=row['scenario'],float(row['sigma_B'])
            t=vs[0]+F(cfg['scenarios'][name][0])**2
            close(float(row['truth_residual']),t-F(float(row['truth_A'])))
            for ref in 'BC':
                cells[name,b,ref].append(paired(row,t,'hat_A','baseline_A'+ref,'paired_loss_A'+ref))
    for group in item['results']:
        name=group['scenario']
        def theory(x,ref):
            return moments([vs[0],x,vs[2]],cfg['scenarios'][name],plan['n'],0,'ABC'.index(ref))['loss_delta']
        for ref in 'BC':
            roots=real_positive_roots(lambda x:theory(x,ref))
            low,high=plan['sigma_B'][0],plan['sigma_B'][-1]
            all_roots=[x for x in roots if low<=x<=high]
            actual=group['bracketed_crossings'][ref]
            assert len(all_roots)==len(actual),(all_roots,actual)
            for got,want in zip(actual,all_roots):
                close(got,want)
            print(name,ref,'independent analytical roots inside study grid',all_roots)
        for cell in group['cells']:
            b,ref=cell['sigma_B'],cell['reference']
            close(cell['analytic_delta'],theory(F(b)**2,ref))
            verify_stats(cells[name,b,ref],cell,'paired_delta','paired_se','ci95')
    print('sweep',Path(plan_path).name,'analytical cells',len(cells),'single-reference signed losses',sum(map(len,cells.values())))


core('examples/bench.json','evidence/report.json','evidence/trials.csv')
core('examples/common-carrier.json','evidence/common-report.json','evidence/common-trials.csv')
sensitivity('examples/reference.json','evidence/reference.json','evidence/reference-trials.csv')

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for which in ['common','rescaled']:
        if which=='common':
            plan=Path('examples/common-reference.json')
        else:
            scale=1e-50
            (d/'scale.json').write_text(json.dumps({'seed':17,'repeats':48,'lengths':[96],
                      'scenarios':{'scaled':[0,0,0]},'sigma':[scale,1.7*scale,.8*scale]}))
            plan = d/'plan.json'
            plan.write_text(json.dumps({'bench':'scale.json','n':96,'sigma_B':[0,1e6],
                                        'scenarios':['scaled']}))
        out=d/'reference.json'; raw=d/'reference.csv'
        out.write_bytes(subprocess.check_output([sys.executable,'-B','sensitivity.py',str(plan),
                                                 '--json','--raw',str(raw)]))
        sensitivity(plan,out,raw)
