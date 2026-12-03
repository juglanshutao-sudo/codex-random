"""Run after the CLI jobs in repro-final.md. No project imports."""
import csv
import sys
from pathlib import Path
import mpmath as m

m.mp.dps=55
root=Path(sys.argv[1])
def rows(p):
    with p.open() as src:return list(csv.DictReader(src))
edge=rows(root/'boundary/load_steps.csv')[-1]
assert edge['status']=='branch_infeasible' and edge['jump']=='False' and not edge['segment']
print('original above-fold counterexample:',edge)
M=m.mpf
for folder,hs,ratio in [('positive','.075','.95'),('thin','.005','0.9999999999999999'),('negative','.25','-1.25'),('fold','.25','-1')]:
    h=M(hs)
    def length(x): return m.sqrt(M('.25')+(h*(1-x))**2)
    def force(x): return 2*(length(0)-length(x))/length(0)*h*(1-x)/length(x)/(2*h)**3
    peak_x=m.findroot(lambda x:m.diff(force,x),(.37,.5))
    p=force(peak_x)*M(ratio)
    states=[s for s in rows(root/folder/'energy.csv') if M(s['factor'])==M(ratio)]
    assert len(states)==(3 if abs(M(ratio))<1 else 2 if abs(M(ratio))==1 else 1)
    extrema=[M(s['x']) for s in states]
    errs=[]
    for x,s in zip(extrema,states):
        val=m.quad(lambda y:force(y)-p,[0,x])
        assert abs(val-M(s['potential']))<M('2e-15')
        curvature=m.diff(force,x)
        assert abs(curvature-M(s['curvature']))<M('2e-14')
        if s['barrier_status']=='to_maximum':
            target=next(M(q['x']) for q in states if q['state']=='maximum')
            barrier=m.quad(lambda y:force(y)-p,[x,target])
            assert barrier>0
            rel=abs(barrier/M(s['barrier'])-1)
            errs.append(float(rel))
            assert rel<M('1e-12')
    print(folder,'factor',ratio,'potential types',[q['state'] for q in states], 'barriers',[s['barrier'] for s in states], 'max relative work error',max(errs,default=None))
