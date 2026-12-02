"""Exact independent day tree with physical expiry-date labels; run from project root."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path
import csv
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

def test(life,cap,days,stay,liquid):
    # Units carry expiry calendar dates; avoids source's mixed-radix state and sparse transition.
    pmfs=[[(0,F(1,4)),(2,F(3,4))],[(1,F(3,4)),(3,F(1,4))]]
    rates=(F(3,4),F(1,4),F(6),F(2))
    @lru_cache(None)
    def solve(day,z,units,policy):
        now_exp=sum(t==day for t in units)
        if day==days:
            choices=[0]
        elif policy=='optimal': choices=range(cap+1)
        else:
            lo,hi,cor=policy
            raw=F((lo,hi)[z]-len(units))
            if cor: raw+=sum(pr*max(0,now_exp-d) for d,pr in pmfs[z])
            choices=[max(0,min(cap,(2*raw+1)//2))]
        opts=[]
        for q in choices:
            cv=q*rates[0]
            for d,pr in pmfs[z]:
                remain=units[d:]
                alive=tuple(t for t in remain if t>day)
                cv+=pr*((len(remain)-len(alive))*rates[3]+len(alive)*rates[1]+max(0,d-len(units))*rates[2])
                if day==days:
                    if liquid: cv+=pr*len(alive)*rates[3]
                else:
                    nextunits=alive+(day+life,)*q
                    cv+=pr*(stay*solve(day+1,z,nextunits,policy)[0]+(1-stay)*solve(day+1,1-z,nextunits,policy)[0])
            opts.append((cv,q))
        return min(opts)
    def init(policy):return (solve(1,0,(),policy)[0]+solve(1,1,(),policy)[0])/2
    opt=init('optimal')
    targets=range((life+1)*cap+1)
    expected={'optimal':(opt,'optimal')}
    for corr,name in [(False,'base'),(True,'adjusted')]:
        expected[name]=min((init((a,b,corr)),(a,b,corr)) for a,b in product(targets,repeat=2))
    cfg=dict(life=life,cap=cap,days=days,persistence=float(stay),demand=[[0,2],[1,3]],probabilities=[[.25,.75],[.75,.25]],
             purchase=.75,holding=.25,shortage=6,expiry=2,liquidation=liquid)
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'cfg.json';p.write_text(json.dumps(cfg))
        for day,z,ages in [(1,0,[0]*life),(days,1,[1]*life),(max(1,days-1),1,[1]+[0]*(life-1))]:
            cmd=[sys.executable,'-B','experiment.py','case','--config',str(p),'--day',str(day),'--regime',('low','high')[z],'--ages',','.join(map(str,ages))]
            policies=json.loads(subprocess.check_output(cmd))['policies']
            for k,v in policies.items():
                c,pol=expected[k]
                assert abs(float(c)-v['cost_from_empty'])<1e-9
                if k!='optimal':assert v['target']==list(pol[:2])
                units=tuple(day+i for i,qty in enumerate(ages) for _ in range(qty))
                # Every predicted optimal order must attain minimum; ties use smallest q.
                assert solve(day,z,units,pol)[1]==v['query_order']
    print('life,cap,days,stay,liquid=',life,cap,days,str(stay),liquid,'costs=',[str(expected[k][0]) for k in ('optimal','base','adjusted')])
def main():
    for c in [(1,2,4,F(0),False),(2,2,4,F(3,4),True),(3,1,5,F(1),False),(3,1,1,F(1,2),True)]:
        test(*c)
    rows=list(csv.DictReader(open('evidence/conditions.csv')))
    grid=list(csv.DictReader(open('evidence/target-grid.csv')))
    counts=[0,0]; maxerr=0
    for row in rows:
        liq=row['liquidation']=='True'; weights=[1,.2,8,int(row['expiry']),int(row['expiry'])*liq]
        for name,flag in [('base','False'),('adjusted','True')]:
            setrows=[g for g in grid if g['life']==row['life'] and g['persistence']==row['persistence'] and g['corrected']==flag]
            assert len(setrows)==((int(row['life'])+1)*4+1)**2
            minimum=min(sum(w*float(g[field]) for w,field in zip(weights,['orders','held_units_days','lost_units','expired_units','ending_units'])) for g in setrows)
            err=abs(minimum-float(row[name]));maxerr=max(err,maxerr);assert err<1e-8
        o,b,a=[float(row[k]) for k in ('optimal','base','adjusted')]
        counts[liq]+=int(b-o>=.001*o and (b-a)/(b-o)>=.5)
    print('grid rows=',len(grid),'main and liquidation support=',counts,'max cost discrepancy=',maxerr)
if __name__=='__main__':main()
