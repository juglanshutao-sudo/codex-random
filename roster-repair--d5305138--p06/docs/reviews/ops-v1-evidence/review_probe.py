"""Independent Cartesian oracle. Does not import production prepare or audit."""
from collections import Counter
from datetime import datetime, timedelta
from itertools import product, combinations
import json
from pathlib import Path
from random import Random
import subprocess
import sys

E=Path(__file__).resolve().parent
P=E.parents[2]
sys.path.insert(0,str(P))
from roster import solve


def oracle(p):
    slots=p['slots']; people=p['employees']; names=[e['id'] for e in people]
    times={s['id']:(datetime.fromisoformat(s['start']),datetime.fromisoformat(s['end'])) for s in slots}
    feasible=[]
    enumerated=0
    for choices in product(names,repeat=len(slots)):
        enumerated+=1; a=dict(zip([s['id'] for s in slots],choices)); valid=True
        for s in slots:
            e=next(e for e in people if e['id']==a[s['id']])
            if s['id'] not in e['available'] or s['skill'] not in e['skills'] or (s['id'] in p['locked'] and a[s['id']]!=p['baseline'][s['id']]):
                valid=False;break
        if not valid: continue
        for name in names:
            assigned=[s['id'] for s in slots if a[s['id']]==name]
            dates=[times[s][0].date().toordinal() for s in assigned]
            if len(set(dates))!=len(dates): valid=False;break
            for x,y in combinations(assigned,2):
                lo,hi=sorted([times[x],times[y]])
                if (hi[0]-lo[1]).total_seconds()<p['rest_minutes']*60: valid=False;break
            if not valid: break
            ds=set(dates)
            if any(all(day+k in ds for k in range(p['max_consecutive']+1)) for day in ds):
                valid=False;break
        if valid:
            counts=Counter(choices)
            score=(sum(a[s]!=v for s,v in p['baseline'].items()),sum(counts[n]**2 for n in names))
            feasible.append((score,a))
    return min((s for s,a in feasible),default=None),[a for s,a in feasible],enumerated


def matrix():
    rng=Random(60083012);cases=[];checks=0
    for i in range(160):
        worker_count=rng.randint(2,4);seat_count=rng.randint(3,6)
        slots=[]
        for j in range(seat_count):
            start=datetime(2031,1,1)+timedelta(days=rng.randrange(4),hours=rng.choice([0,8,16,23]))
            end=start+timedelta(hours=rng.choice([1,4,8,16,30]))
            slots.append(dict(id=f'S{j}',start=start.isoformat(timespec='minutes'),end=end.isoformat(timespec='minutes'),skill=rng.choice(['desk','tech'])))
        names=[chr(65+j) for j in range(worker_count)]
        employees=[dict(id=n,skills=[s for s in ['desk','tech'] if rng.random()<.9],available=[s['id'] for s in slots if rng.random()<.9]) for n in names]
        baseline={s['id']:rng.choice(names) for s in slots if rng.random()<.75}
        p=dict(employees=employees,slots=slots,baseline=baseline,locked=[s for s in baseline if rng.random()<.15],rest_minutes=rng.choice([0,60,480,720]),max_consecutive=rng.choice([1,2,4]))
        expected,feasible,count=oracle(p);checks+=count;r=solve(p,nodes=1000000)
        assert r['status']==('optimal' if expected is not None else 'infeasible'),(i,p,r,expected)
        assert r['objective']==(list(expected) if expected is not None else None),(i,p,r,expected)
        if feasible: assert r['assignment'] in feasible
        cases.append({'case':i,'input':p,'result':r,'oracle_objective':expected,'enumerated':count,'feasible_count':len(feasible)})
    # Four unchanged baseline assignments outrank a fairer changed assignment.
    p={'employees':[dict(id=n,skills=['desk'],available=[f'S{i}' for i in range(4)]) for n in 'ABC'],
       'slots':[dict(id=f'S{i}',start=f'2031-01-0{i+1}T08:00',end=f'2031-01-0{i+1}T12:00',skill='desk') for i in range(4)],
       'baseline':{f'S{i}':'A' for i in range(4)},'locked':[],'rest_minutes':720,'max_consecutive':4}
    assert solve(p)['objective']==[0,16]
    assert min(sum(Counter(a.values())[n]**2 for n in 'ABC') for a in oracle(p)[1])==6
    assert solve(p,nodes=0)['status']=='unknown'
    assert solve(p,seconds=0)['status']=='unknown'
    (E/'oracle-matrix.json').write_text(json.dumps(cases,indent=2)+'\n')
    summary={'cases':len(cases),'enumerated_assignments':checks,'optimal_cases':sum(c['result']['status']=='optimal' for c in cases),'infeasible_cases':sum(c['result']['status']=='infeasible' for c in cases),'priority_witness':[0,16],'zero_node_and_zero_time_are_unknown':True}
    (E/'oracle-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))


def cli():
    logs=[]
    def call(args,expected=0):
        r=subprocess.run([sys.executable,'cli.py',*map(str,args)],cwd=P,text=True,capture_output=True)
        logs.append({'argv':[sys.executable,'cli.py',*map(str,args)],'returncode':r.returncode,'expected':expected,'stdout':r.stdout,'stderr':r.stderr})
        (E/'commands.json').write_text(json.dumps(logs,indent=2)+'\n');assert r.returncode==expected,logs[-1]
    week=E/'week';ill=E/'illness';conflict=E/'conflict';cutoff=E/'cutoff';repeat=E/'reopened'
    call(['solve','examples/club-week.json',week])
    call(['solve',week/'next-session.json',ill,'--absent','Jo','tech-4','--lock','desk-1','--lock','tech-1'])
    call(['verify',ill/'session.json',ill/'result.json'])
    call(['solve',week/'next-session.json',conflict,'--absent','Jo','desk-1','--lock','desk-1'],3)
    call(['solve','examples/club-week.json',cutoff,'--nodes','12'],4)
    call(['verify',cutoff/'session.json',cutoff/'result.json'])
    call(['solve',ill/'session.json',repeat])
    assert (repeat/'result.json').read_bytes()==(ill/'result.json').read_bytes()
    assert (repeat/'schedule.csv').read_bytes()==(ill/'schedule.csv').read_bytes()
    original=(ill/'result.json').read_bytes()
    call(['solve','examples/club-week.json',ill],2)
    assert (ill/'result.json').read_bytes()==original
    bad=json.loads(original);bad['objective'][0]+=1
    (E/'forged-result.json').write_text(json.dumps(bad))
    call(['verify',ill/'session.json',E/'forged-result.json'],2)
    call(['solve','examples/club-week.json',E/'bad-lock','--lock','unknown'],2)
    assert not (E/'bad-lock').exists()
    call(['solve','examples/club-week.json',E/'bad-budget','--nodes','-1'],2)
    assert not (E/'bad-budget').exists()
    summary={name:json.loads((E/name/'result.json').read_text()) for name in ['week','illness','conflict','cutoff']}
    assert summary['week']['objective']==[0,26] and summary['illness']['objective']==[1,28]
    (E/'cli-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('CLI commands:',len(logs))


if __name__=='__main__':
    matrix();cli()
