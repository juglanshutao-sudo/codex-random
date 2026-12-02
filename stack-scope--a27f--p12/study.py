"""Compare design choices, an independent grid enclosure, and seed convergence."""
import copy
from fractions import Fraction as F
import json
import math
from pathlib import Path
from statistics import mean

import stackscope as s

HERE=Path(__file__).resolve().parent


def input_cdf(p, x):
    """Single size's physical CDF from areas of rectangles or triangles."""
    if x <= p.lo:
        return F(0)
    if x >= p.hi:
        return F(1)
    width=p.hi-p.lo
    if p.law=='uniform':
        return (x-p.lo)/width
    if x <= p.mode:
        return (x-p.lo)**2/(width*(p.mode-p.lo))
    return 1-(p.hi-x)**2/(width*(p.hi-p.mode))


def grid_bracket(model, step):
    # Grid event masses use integer polynomial convolution; no formula from exact_yield.
    origin=model.offset
    counts=[1]
    variables=0
    for p in model.parts:
        origin+=min(p.c*p.lo,p.c*p.hi)
        span=abs(p.c)*(p.hi-p.lo)
        if not span:
            continue
        bins=span/step
        if bins.denominator!=1:
            raise ValueError('fixture widths must be integer multiples of grid step')
        variables+=1
        start=p.lo if p.c>0 else p.hi
        cuts=[input_cdf(p,start+k*step/p.c) for k in range(int(bins)+1)]
        masses=[abs(b-a) for a,b in zip(cuts,cuts[1:])]
        lcm=math.lcm(*(m.denominator for m in masses))
        weights=[int(m*lcm) for m in masses]
        following=[0]*(len(counts)+len(weights)-1)
        for i,w in enumerate(weights):
            for j,v in enumerate(counts):
                following[i+j]+=w*v
        counts=following
    low,high=model.acceptance
    certain=possible=0
    for i,count in enumerate(counts):
        left, right=origin+i*step, origin+(i+variables)*step
        if left>=low and right<=high:
            certain+=count
        if left<high and right>low:
            possible+=count
    return F(certain,sum(counts)),F(possible,sum(counts))


def study():
    raw=json.loads((HERE/'examples/carriage.json').read_text())
    model=s.parse_model(raw)
    base=s.analyze(model,100,0)
    exact=F(base['exact_yield']['fraction'])
    target=float(exact)
    target_mean=float(F(base['analytic_mean']))
    target_var=float(F(base['analytic_variance']))
    print('Independent quantized input enclosure, exact mixed-law yield', exact)
    for step in [F(1,100),F(1,400),F(1,1600)]:
        a,b=grid_bracket(model,step)
        assert a<=exact<=b
        print(f'grid_mm={float(step):.6f} yield_lower={float(a):.8f} yield_upper={float(b):.8f}')
    print('Independent seeds 100..115, prefix sample count, yield/mean RMSE, variance MAE, Wilson coverage')
    for n in [512,2048,8192,32768]:
        rows=[s.analyze(model,n,seed)['simulation'] for seed in range(100,116)]
        rmse=lambda values:math.sqrt(mean(x*x for x in values))
        yield_rmse=rmse([r['yield']-target for r in rows])
        mean_rmse=rmse([r['mean']-target_mean for r in rows])
        var_mae=mean(abs(r['variance']-target_var) for r in rows)
        covered=sum(r['yield_wilson95'][0]<=target<=r['yield_wilson95'][1] for r in rows)
        print(f'n={n:5d} yield_rmse={yield_rmse:.8f} mean_rmse_mm={mean_rmse:.8f} var_mae_mm2={var_mae:.8f} cover={covered}/16')
    print('Design scenarios, exact support, variance, probability')
    pocket=copy.deepcopy(raw)
    pocket['components'][0].update(minus='-.03',plus='.07')
    slide=copy.deepcopy(raw)
    slide['components'][1].update(minus='-.015',plus='.035', mode_deviation='.02')
    shared=copy.deepcopy(raw)
    shared['components'].pop()
    shared['components'][-1].update(name='同一厚度的成对衬片',coefficient=-2)
    for name,case in [('baseline',raw),('narrow-pocket',pocket),('narrow-slide',slide),('shared-liner-size',shared)]:
        r=s.analyze(s.parse_model(case),100,0)
        print(name, 'range=',[r['bounds'][k]['value'] for k in ('low','high')],
              'variance=',r['analytic_variance'], 'yield=',r['exact_yield']['fraction'],
              f"({float(F(r['exact_yield']['fraction'])):.6%})")


if __name__=='__main__':
    study()
