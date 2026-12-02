"""Independent all-legal-prefix oracle; no production parser/audit in truth function."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
import itertools,json,random,sys,subprocess,shutil,copy,time

E=Path(__file__).resolve().parent
P=E.parents[2]
sys.path.insert(0,str(P))
from roster import solve,rejection
from relaxation import evaluate

def utc(): return datetime.now(timezone.utc).isoformat()
commands=[]
def cmd(argv, expected=0, cwd=None):
    begin=utc()
    p=subprocess.run([str(x) for x in argv],cwd=cwd or P,capture_output=True,text=True,timeout=120)
    r=dict(argv=[str(x) for x in argv],cwd=str(cwd or P),started=begin,ended=utc(),exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    commands.append(r);(E/'commands.json').write_text(json.dumps(commands,indent=2,ensure_ascii=False)+'\n')
    assert p.returncode==expected,r
    return p.stdout

def objective(p,a):
    return (sum(a[s]!=w for s,w in p['baseline'].items()),sum(list(a.values()).count(w['id'])**2 for w in p['employees']))

def legal(p,a):
    workers={w['id']:w for w in p['employees']}
    duties={w:[] for w in workers}
    for s in p['slots']:
        if s['id'] not in a: continue
        w=a[s['id']]
        if s['skill'] not in workers[w]['skills'] or s['id'] not in workers[w]['available']: return False
        if s['id'] in p['locked'] and w!=p['baseline'][s['id']]: return False
        duties[w].append((datetime.fromisoformat(s['start']),datetime.fromisoformat(s['end'])))
    for shifts in duties.values():
        days=sorted(x[0].date().toordinal() for x in shifts)
        if len(set(days))!=len(days): return False
        if any(all(start+k in days for k in range(p['max_consecutive']+1)) for start in days): return False
        for first,second in itertools.combinations(sorted(shifts),2):
            if (second[0]-first[1]).total_seconds()<60*p['rest_minutes']: return False
    return True

def generated(index,rng):
    nw=rng.randrange(2,5); ns=rng.randrange(3,7)
    names=list('ABCD')[:nw]
    origin=datetime(2033,3,1)
    slots=[]
    for k in range(ns):
        start=origin+timedelta(days=rng.randrange(5),hours=rng.choice([6,8,16,23]))
        end=start+timedelta(hours=rng.choice([1,4,8,10,30]))
        slots.append(dict(id=f'S{k}',skill=rng.choice(['desk','tech']),start=start.isoformat(timespec='minutes'),end=end.isoformat(timespec='minutes')))
    generous=index%3==0
    workers=[dict(id=w,skills=[s for s in ('desk','tech') if generous or rng.random()<.85],
                  available=[s['id'] for s in slots if generous or rng.random()<.87]) for w in names]
    baseline={s['id']:rng.choice(names) for s in slots if rng.random()<.68}
    return dict(employees=workers,slots=slots,baseline=baseline,
                locked=[s for s in baseline if rng.random()<.12],
                rest_minutes=rng.choice([0,60,480,720]),max_consecutive=rng.choice([1,2,3,5]))

def engineered():
    slots=[dict(id=f'd{k}',skill='desk',start=f'2033-03-0{k+1}T08:00',end=f'2033-03-0{k+1}T12:00') for k in range(4)]
    p=dict(slots=slots,employees=[dict(id=w,skills=['desk'],available=[s['id'] for s in slots]) for w in 'ABC'],
           baseline={s['id']:'A' for s in slots},locked=[],rest_minutes=0,max_consecutive=4)
    # Multiple promises to the same person on one day cannot all be retained.
    q=copy.deepcopy(p)
    for i,s in enumerate(q['slots']):
        day=i//2+1;s['start']=f'2033-03-0{day}T08:00';s['end']=f'2033-03-0{day}T12:00'
    # Exact rest boundary across a midnight and a later gap.
    r=copy.deepcopy(p)
    r['slots'][0]['start']='2033-03-01T23:00';r['slots'][0]['end']='2033-03-02T08:00'
    r['slots'][1]['start']='2033-03-02T16:00';r['slots'][1]['end']='2033-03-02T18:00'
    r['rest_minutes']=480;r['locked']=['d0','d1']
    # Oversubscribed same-day skill domain, and an impossible pinned identity.
    s=copy.deepcopy(q);s['employees']=s['employees'][:1]
    t=copy.deepcopy(p);t['locked']=['d0'];t['employees'][0]['available'].remove('d0')
    return [p,q,r,s,t]

rng=random.Random(6251202)
inputs=engineered()+[generated(i,rng) for i in range(144)]
matrix=[];prefixes=[];enumerated=0;full_feasible=0;conflicts=0;unseen_dead_ends=0;low_budget=[]
for case,p in enumerate(inputs):
    times={s['id']:(datetime.fromisoformat(s['start']),datetime.fromisoformat(s['end'])) for s in p['slots']}
    slots=sorted(p['slots'],key=lambda s:(times[s['id']][0],s['id']))
    ids=[s['id'] for s in slots]; names=sorted(w['id'] for w in p['employees'])
    completions={}
    optimum=None
    for values in itertools.product(names,repeat=len(slots)):
        enumerated+=1;a=dict(zip(ids,values))
        if not legal(p,a): continue
        full_feasible+=1;score=objective(p,a)
        optimum=score if optimum is None else min(optimum,score)
        for i in range(len(slots)+1):
            key=values[:i]
            if key not in completions: completions[key]=[score,list(score),0]
            rec=completions[key];rec[0]=min(rec[0],score)
            rec[1]=[min(x,y) for x,y in zip(rec[1],score)];rec[2]+=1
    actual=solve(p,nodes=2000000)
    if optimum is None: assert actual['status']=='infeasible' and actual['assignment'] is None,(case,p,actual)
    else:
        assert actual['status']=='optimal' and tuple(actual['objective'])==optimum,(case,p,optimum,actual)
        assert legal(p,actual['assignment']) and objective(p,actual['assignment'])==optimum
    checked=0
    for length in range(len(slots)+1):
        for values in itertools.product(names,repeat=length):
            prefix=dict(zip(ids,values))
            if not legal(p,prefix): continue
            history={n:[] for n in names}
            for slot in slots[:length]:
                sid=slot['id'];h=history[prefix[sid]];streak=1
                if h and (times[sid][0].date()-times[h[-1][0]][0].date()).days==1: streak=h[-1][1]+1
                h.append((sid,streak))
            change=sum(s in prefix and prefix[s]!=n for s,n in p['baseline'].items())
            def reject(e,s): return rejection(e,s,history,times,p['baseline'],set(p['locked']),p)
            bound,conflict=evaluate(slots[length:],p['employees'],history,times,p['baseline'],change,reject)
            truth=completions.get(values)
            if truth:
                assert conflict is None,(case,p,prefix,conflict,truth)
                assert bound[0]<=truth[1][0] and bound[1]<=truth[1][1],(case,p,prefix,bound,truth)
                assert bound<=truth[0]
            elif conflict: conflicts+=1
            else: unseen_dead_ends+=1
            prefixes.append(dict(case=case,prefix=prefix,actual_bound=bound,conflict=conflict,
                                 exact_best=truth[0] if truth else None,component_minima=truth[1] if truth else None,
                                 feasible_completions=truth[2] if truth else 0))
            checked+=1
    matrix.append(dict(case=case,input=p,exact_optimum=optimum,actual=actual,legal_prefixes=checked))
    for budget in [0,1,2,7,12]:
        result=solve(p,nodes=budget)
        if result['status']=='optimal': assert tuple(result['objective'])==optimum
        if result['status']=='infeasible': assert optimum is None
        if result['assignment'] is not None:
            assert legal(p,result['assignment']) and objective(p,result['assignment'])==tuple(result['objective'])
        low_budget.append(dict(case=case,budget=budget,result=result))
assert solve(inputs[0],seconds=0)['status']=='unknown'
assert solve(inputs[0])['objective']==[0,16]
assert legal(inputs[0],dict(zip([s['id'] for s in inputs[0]['slots']],['A','B','C','A'])))
assert objective(inputs[0],dict(zip([s['id'] for s in inputs[0]['slots']],['A','B','C','A'])))==(2,6)
(E/'cases.json').write_text(json.dumps(matrix,ensure_ascii=False,indent=2)+'\n')
(E/'prefixes.json').write_text(json.dumps(prefixes,ensure_ascii=False,indent=2)+'\n')
(E/'budget-results.json').write_text(json.dumps(low_budget,ensure_ascii=False,indent=2)+'\n')

portable=E/'portable';portable.mkdir(exist_ok=True)
for name in ['cli.py','roster.py','relaxation.py','verify.py']: shutil.copyfile(P/name,portable/name)
def cli(*args,expected=0): return cmd([sys.executable,portable/'cli.py',*args],expected,portable)
cli('solve',P/'examples/club-week.json',E/'week')
assert json.loads((E/'week/result.json').read_text())['objective']==[0,26]
cli('solve',E/'week/next-session.json',E/'illness','--absent','Jo','tech-4','--lock','desk-1','--lock','tech-1')
ill=json.loads((E/'illness/result.json').read_text());assert ill['objective']==[1,28]
effective=json.loads((E/'illness/session.json').read_text())
assert legal(effective,ill['assignment']) and objective(effective,ill['assignment'])==(1,28)
cli('verify',E/'illness/session.json',E/'illness/result.json')
cli('solve',E/'illness/session.json',E/'reopened')
for name in ('result.json','schedule.csv','impact.csv','next-session.json','session.json','brief.txt'):
    assert (E/'illness'/name).read_bytes()==(E/'reopened'/name).read_bytes(),name
cli('solve',E/'week/next-session.json',E/'conflict','--absent','Jo','desk-1','--lock','desk-1',expected=3)
assert json.loads((E/'conflict/result.json').read_text())['status']=='infeasible'
cli('solve',P/'examples/club-week.json',E/'cutoff','--nodes','12',expected=4)
cut=json.loads((E/'cutoff/result.json').read_text())
assert cut['status']=='unknown' and cut['assignment'] is not None
cli('verify',E/'cutoff/session.json',E/'cutoff/result.json')
cli('solve',P/'examples/club-week.json',E/'zero-seconds','--seconds','0',expected=4)
cli('solve',P/'examples/ten-day-repair.json',E/'ten-day','--nodes','12000')
assert json.loads((E/'ten-day/result.json').read_text())['objective']==[1,100]
cli('verify',E/'ten-day/session.json',E/'ten-day/result.json')
before={p.name:p.read_bytes() for p in (E/'illness').iterdir()}
cli('solve',P/'examples/club-week.json',E/'illness',expected=2)
assert before=={p.name:p.read_bytes() for p in (E/'illness').iterdir()}
for flags,label in [(['--nodes','-1'],'bad-budget'),(['--seconds','nan'],'bad-time'),(['--lock','missing'],'bad-lock'),(['--absent','ghost','desk-1'],'bad-absence')]:
    cli('solve',P/'examples/club-week.json',E/label,*flags,expected=2)
    assert not (E/label).exists()
forged=copy.deepcopy(ill);forged['objective'][1]-=1
(E/'forged-objective.json').write_text(json.dumps(forged))
cli('verify',E/'illness/session.json',E/'forged-objective.json',expected=2)
cmd([sys.executable,'-m','unittest','-v'])
bench=json.loads(cmd([sys.executable,'experiments/benchmark.py']))
(E/'fresh-benchmark.json').write_text(json.dumps(bench,indent=2)+'\n')
summary=dict(reviewer='/root/review_ops',implementation_participation=False,completed=utc(),
    cases=len(inputs),full_assignments_enumerated=enumerated,full_assignments_feasible=full_feasible,
    optimal_cases=sum(x['exact_optimum'] is not None for x in matrix),infeasible_cases=sum(x['exact_optimum'] is None for x in matrix),
    all_legal_prefixes=len(prefixes),impossible_prefixes_detected=conflicts,impossible_prefixes_not_detected=unseen_dead_ends,
    low_budget_runs=len(low_budget),bounded_unknown_with_incumbent=sum(r['result']['status']=='unknown' and r['result']['assignment'] is not None for r in low_budget),
    cli_commands=len(commands)-2,command_count=len(commands),outcome='pass')
(E/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
