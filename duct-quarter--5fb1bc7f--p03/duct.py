"""Plane-wave, lossless duct transformer. SI internally, cm² at the input."""
import argparse
import cmath
import csv
import itertools
import json
import math
import sys
from pathlib import Path

DEFAULT = dict(inlet_cm2=1., outlet_cm2=4., f0_hz=1000., speed_m_s=343., density_kg_m3=1.2,
               length_pct=0., area_pct=0., threshold_pct=5.)
LIMITS = dict(inlet_cm2=(.01,1000), outlet_cm2=(.01,1000), f0_hz=(10,20000),
              speed_m_s=(100,2000), density_kg_m3=(.1,20), length_pct=(-20,20),
              area_pct=(-30,30), threshold_pct=(.01,99.99))
METHODS = ('geometric','arithmetic','direct')
LOW, HIGH = .1, 1.9

def validate(raw):
    if not isinstance(raw,dict) or set(raw)!=set(DEFAULT):
        raise ValueError('字段必须与 examples/nominal.json 一致')
    out = {}
    for k,(lo,hi) in LIMITS.items():
        v=raw[k]
        if type(v) not in (int,float) or not lo<=v<=hi:
            raise ValueError(f'{k} 需要在 [{lo}, {hi}] 范围内填写有限数值')
        out[k]=float(v)
    return out

def parameters(p,method):
    s1,s3=p['inlet_cm2']*1e-4,p['outlet_cm2']*1e-4
    sm=(math.sqrt(s1*s3) if method=='geometric' else (s1+s3)/2)*(1+p['area_pct']/100)
    length=p['speed_m_s']/(4*p['f0_hz'])*(1+p['length_pct']/100)
    rc=p['density_kg_m3']*p['speed_m_s']
    return (rc/s1,rc/sm,rc/s3,0 if method=='direct' else length,
            p['f0_hz']/p['speed_m_s'])

def scatter(q,x):
    """With e^(iωt), map downstream (p,U) to upstream via [A,B;C,D]."""
    z1,zm,z3,length,f_over_c=q
    theta=2*math.pi*x*f_over_c*length
    A=math.cos(theta)
    B=1j*zm*math.sin(theta)
    C=1j*math.sin(theta)/zm
    # Outlet has only an outgoing wave, U3 = p3/z3.
    h=A+B/z3
    u=z1*(C+A/z3)
    reflection=(h-u)/(h+u)
    transmitted=2/(h+u)
    return reflection, abs(reflection)**2, abs(transmitted)**2*z1/z3

def interfaces(q,x):
    z1,zm,z3,length,f_over_c=q
    r12=(zm-z1)/(zm+z1)
    r23=(z3-zm)/(z3+zm)
    phase=cmath.exp(-4j*math.pi*x*f_over_c*length)
    return (r12+r23*phase)/(1+r12*r23*phase)

def power_extrema(q):
    """Power at the half-wave and quarter-wave phases."""
    z1,zm,z3,_,_=q
    full=((z1-z3)/(z1+z3))**2
    quarter=((z1*z3-zm**2)/(z1*z3+zm**2))**2
    return full,quarter

def equal_power(a,b):
    # Covers rounding in a product and a subtraction of nearly equal impedances.
    return abs(a-b)<=16*math.ulp(1.)*max(math.sqrt(max(a,b)),1e-12)

def interval(lo=None,hi=None,lc=False,rc=False):
    return dict(status='outside' if lo is None else ('censored' if lc or rc else 'bounded'),
                low=lo,high=hi,width=0. if lo is None else hi-lo,left_censored=lc,right_censored=rc)

def band(q,limit,anchor=1.):
    """Bracket on every turning point, so even a narrow stopband is detected."""
    half,quarter=power_extrema(q)
    phase=q[3]*q[4]
    if not phase:
        quarter=half
    low,high=sorted((half,quarter))
    if limit>high or equal_power(limit,high):
        return interval(LOW,HIGH,True,True)
    if equal_power(limit,low):
        # A minimum merely touching the threshold is a singleton.
        quarter_turns=4*phase*anchor
        n=round(quarter_turns)
        if n%2==(quarter<half) and abs(n-quarter_turns)<=8*math.ulp(1.):
            return interval(anchor,anchor)
        return interval()
    if limit<low:
        return interval()
    inside=lambda x: scatter(q,x)[1]<=limit
    if not inside(anchor) and not equal_power(scatter(q,anchor)[1],limit):
        return interval()
    def locate(boundary):
        phase=q[3]*q[4]
        turn=[n/(4*phase) for n in range(1,8) if min(anchor,boundary)<n/(4*phase)<max(anchor,boundary)] if phase else []
        a=anchor
        for b in sorted(turn,key=lambda v:abs(v-anchor))+[boundary]:
            if not inside(b):
                for _ in range(56):
                    m=(a+b)/2
                    if inside(m):
                        a=m
                    else:
                        b=m
                return a,False
            a=b
        return boundary,True
    lo,lc=locate(LOW)
    hi,rc=locate(HIGH)
    return interval(lo,hi,lc,rc)

def best_band(q,limit):
    """Finite-window optimum, including off-design minima and window edges."""
    half,quarter=power_extrema(q)
    phase=q[3]*q[4]
    if not phase or equal_power(half,quarter):
        return dict(kind='flat',frequency=None,min_r=scatter(q,1.)[1],band=band(q,limit))
    # R/(1-R) interpolates between its two extrema with cos²(theta).
    # Include both ends since the preferred extremum may lie outside the window.
    turns=range(math.ceil(LOW*4*phase),math.floor(HIGH*4*phase)+1)
    nodes=[n/(4*phase) for n in turns if n%2==(quarter<half)]
    if nodes:
        anchor=min(nodes,key=lambda x:(abs(x-1.),x))
    else:
        anchor=min((LOW,HIGH),key=lambda x:scatter(q,x)[1])
    kind='window_edge' if anchor in (LOW,HIGH) else 'interior'
    return dict(kind=kind,frequency=anchor,min_r=scatter(q,anchor)[1],band=band(q,limit,anchor))

def evaluate(raw):
    p=validate(raw)
    xs=[.1+i*.005 for i in range(361)]
    series={}
    for method in METHODS:
        q=parameters(p,method)
        values=[scatter(q,x) for x in xs]
        series[method]=dict(r=[v[1] for v in values],t=[v[2] for v in values],
            design_r=scatter(q,1.)[1],length_mm=q[3]*1000,
            middle_cm2=p['density_kg_m3']*p['speed_m_s']/q[1]*1e4 if method!='direct' else None,
            energy_error=max(abs(r+t-1) for _,r,t in values),
            interface_error=max(abs(v[0]-interfaces(q,x)) for x,v in zip(xs,values)),
            band=band(q,p['threshold_pct']/100),best=best_band(q,p['threshold_pct']/100))
    return dict(input=p,x=xs,series=series)

def curve_rows(result):
    for i,x in enumerate(result['x']):
        yield [x*result['input']['f0_hz'],x]+[result['series'][m][k][i] for m in METHODS for k in ('r','t')]

def curve_csv(result,stream):
    writer=csv.writer(stream)
    writer.writerow(['frequency_hz','f_over_f0']+[f'{m}_{k}' for m in METHODS for k in ('R_power','T_power')])
    writer.writerows(curve_rows(result))

def analyze(path,out):
    result=evaluate(json.loads(path.read_text()))
    out.mkdir(parents=True,exist_ok=True)
    (out/'input.json').write_text(json.dumps(result['input'],indent=2)+'\n')
    with (out/'curve.csv').open('w',newline='') as f:
        curve_csv(result,f)
    summary={m:{k:v for k,v in result['series'][m].items() if k not in ('r','t')} for m in METHODS}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary['geometric'],ensure_ascii=False))

def study(out):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for ratio,length,area in itertools.product((2,4,9,16),(-10,-5,0,5,10),(-10,0,10)):
        result=evaluate(dict(DEFAULT,outlet_cm2=ratio,length_pct=length,area_pct=area))
        for method,s in result['series'].items():
            rows.append(dict(ratio=ratio,length_pct=length,area_pct=area,method=method,design_r=s['design_r'],
                              **s['band'],energy_error=s['energy_error'],interface_error=s['interface_error']))
    with (out/'conditions.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    violations=[]
    for length,area in itertools.product((-10,-5,0,5,10),(-10,0,10)):
        group=[r for r in rows if (r['length_pct'],r['area_pct'],r['method'])==(length,area,'geometric')]
        for a,b in zip(group,group[1:]):
            if b['width']>=a['width']:
                violations.append(dict(length_pct=length,area_pct=area,pair=[a['ratio'],b['ratio']],widths=[a['width'],b['width']]))
    nominal=[r for r in rows if (r['length_pct'],r['area_pct'],r['method'])==(0,0,'geometric')]
    report=dict(conditions=len(rows)//3,methods=len(rows),sampled_frequencies_per_curve=361,
                nominal_design_r={r['ratio']:r['design_r'] for r in nominal},
                nominal_band={r['ratio']:[r['low'],r['high']] for r in nominal},
                max_energy_error=max(r['energy_error'] for r in rows),max_interface_error=max(r['interface_error'] for r in rows),
                width_order_violations=violations,
                excluded_design_points={m:sum(r['status']=='outside' for r in rows if r['method']==m) for m in METHODS})
    (out/'study.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('analyze')
    a.add_argument('input',type=Path)
    a.add_argument('out',type=Path)
    s=sub.add_parser('study')
    s.add_argument('out',type=Path)
    args=parser.parse_args()
    try:
        if args.cmd=='analyze':
            analyze(args.input,args.out)
        else:
            study(args.out)
    except (OSError,ValueError) as e:
        sys.exit(f'输入或输出错误：{e}')
if __name__=='__main__':
    main()
