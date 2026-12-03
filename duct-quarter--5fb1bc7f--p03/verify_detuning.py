"""Compare the new window optimum to a dense area-based scalar reference."""
import csv
import itertools
import math
from pathlib import Path
from duct import DEFAULT, LOW, HIGH, evaluate

def profile(p,method):
    a,b=p['inlet_cm2'],p['outlet_cm2']
    m=(math.sqrt(a*b) if method=='geometric' else (a+b)/2)*(1+p['area_pct']/100)
    A=(a-b)**2/(4*a*b)
    B=(m*m-a*b)**2/(4*a*b*m*m)
    def power(x):
        t=0 if method=='direct' else math.pi*x*(1+p['length_pct']/100)/2
        g=A*math.cos(t)**2+B*math.sin(t)**2
        return g/(1+g)
    return power

def run():
    rows=[]
    grid=[LOW+(HIGH-LOW)*i/3600 for i in range(3601)]
    recovered={m:0 for m in ('geometric','arithmetic','direct')}
    max_error=0.
    cases=[(1,b,l,a) for b,l,a in itertools.product((2,4,9,16),(-10,-5,0,5,10),(-10,0,10))]
    # Area overshoot makes even-phase reflection smaller. In the first added case
    # the minimum sits at a scan boundary; in the second a half-wave lies in range.
    cases += [(1,1,0,25),(1,1,15,25),(.5,.5,0,0)]
    for index,(a,b,l,delta) in enumerate(cases):
        p=dict(DEFAULT,inlet_cm2=a,outlet_cm2=b,length_pct=l,area_pct=delta)
        for m,s in evaluate(p)['series'].items():
            exact=s['best']
            ref=profile(p,m)
            powers=[ref(x) for x in grid]
            dense=min(powers)
            error=abs(exact['min_r']-dense)
            max_error=max(max_error,error)
            assert exact['min_r']<=dense+1e-13 and error<2e-6
            span=exact['band']
            if span['low'] is None:
                assert dense>.05-1e-14
            else:
                lo,hi=span['low'],span['high']
                for edge,censored in [(lo,span['left_censored']),(hi,span['right_censored'])]:
                    if not censored:
                        assert abs(ref(edge)-.05)<1e-12
                assert all(pow<=.05+1e-12 for x,pow in zip(grid,powers) if lo<=x<=hi)
            rescue=s['band']['status']=='outside' and span['status']!='outside'
            if rescue and index<60: recovered[m]+=1
            rows.append(dict(inlet=a,outlet=b,length_pct=l,area_pct=delta,method=m,
                        design_status=s['band']['status'],minimum_kind=exact['kind'],frequency=exact['frequency'],
                        minimum_r=exact['min_r'],band_low=span['low'],band_high=span['high'],dense_minimum=dense,
                        recovered=rescue))
    example=evaluate(dict(DEFAULT,outlet_cm2=16,length_pct=10))['series']['geometric']
    assert abs(example['best']['frequency']-1/1.1)<1e-14 and example['band']['status']=='outside'
    assert rows[-9]['minimum_kind']=='window_edge'
    assert rows[-6]['minimum_kind']=='interior'
    assert all(v['minimum_kind']=='flat' for v in rows[-3:])
    out=Path('evidence/v3')
    out.mkdir(exist_ok=True)
    with (out/'detuning.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('60 registered and 3 additional cases, 3 methods, independent 3601-point scan')
    print('Max absolute minimum-power difference against dense reference:',max_error)
    print('Design-point failures with a recovered off-design band (60 registered):',recovered)
    print('16:1 +10% length, geometric:',example['best'])
if __name__=='__main__':run()
