"""Fresh independent V3 review. Reviewer /root/review_ops; no production edits."""
from pathlib import Path
from datetime import datetime, timezone
import json, sys, subprocess, shutil, random, copy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT))
from counter import Counter, minute, label

log = []
def now(): return datetime.now(timezone.utc).isoformat()
def command(argv, expected=0, cwd=None):
    begin = now()
    p = subprocess.run([str(x) for x in argv], cwd=cwd or PROJECT,
                       capture_output=True, text=True, timeout=90)
    row = dict(argv=[str(x) for x in argv], cwd=str(cwd or PROJECT), started=begin,
               ended=now(), exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)
    log.append(row)
    (HERE/'commands.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
    assert p.returncode == expected, row
    return json.loads(p.stdout) if p.stdout.strip().startswith(('{','[')) else p.stdout

base = minute('2034-06-01T08:00Z')
T = lambda n: label(base+n)
def create():
    d=Counter()
    for i,c in enumerate([5,2,0]): d.apply(T(0),'asset',dict(serial='ABC'[i],clean=c))
    d.apply(T(0),'kit',dict(name='K',items=list('ABC')))
    return d

def physical_starts(d, target, duration, lo, hi):
    """Enumerate minute cells, with no production interval/conflict/plan helper."""
    ids=d.kits[target] if target in d.kits else [target]
    unknown=any(d.assets[s]['repair'] or any(b['state']=='out' and
        s in b['outstanding'] and d.clock>=b['end'] for b in d.bookings.values()) for s in ids)
    possible=[]
    for start in range(lo,hi-duration+1):
        if unknown: continue
        good=True
        for s in ids:
            a=d.assets[s]
            if a['ready'] is not None and start<a['ready']: good=False
            needed=set(range(start,start+duration+a['clean']))
            for b in d.bookings.values():
                active=(b['state']=='reserved' and s in b['items']) or (b['state']=='out' and s in b['outstanding'])
                if active and needed.intersection(range(b['start'],b['end']+a['clean'])): good=False
        if good: possible.append(start)
    return possible

rng=random.Random(7512026)
cases=[]
for seed in range(72):
    d=Counter()
    clean=[rng.randrange(8) for _ in range(3)]
    for s,c in zip('ABC',clean): d.apply(T(0),'asset',dict(serial=s,clean=c))
    d.apply(T(0),'kit',dict(name='K',items=list('ABC')))
    # Install calendars using an independent cell intersection criterion.
    accepted=[]
    for j in range(18):
        s=rng.choice('ABC'); lo=rng.randrange(5,101); hi=lo+rng.randrange(1,16)
        a=d.assets[s]
        if any(s==old[0] and set(range(base+lo,base+hi+a['clean'])).intersection(
            range(base+old[1],base+old[2]+a['clean'])) for old in accepted): continue
        d.apply(T(0),'reserve',dict(key=f'r{j}',person='review',target=s,start=T(lo),end=T(hi)))
        accepted.append((s,lo,hi))
    for duration in (1,4,9,17):
        for target in ('A','K'):
            lo=base+rng.randrange(0,35); hi=base+rng.randrange(70,141)
            expected=physical_starts(d,target,duration,lo,hi)
            result=d.find_slot(target,duration,label(lo),label(hi))
            actual=[x for span in result['start_ranges'] for x in range(minute(span['first']),minute(span['last'])+1)]
            assert actual==expected,(seed,accepted,duration,target,result,expected)
            assert result['earliest']==(dict(start=label(expected[0]),end=label(expected[0]+duration)) if expected else None)
            cases.append(dict(seed=seed,clean=clean,calendar=accepted,target=target,duration=duration,
                              first=label(lo),last=label(hi),expected=[label(x) for x in expected],actual=result))

# Reachable custody / return / repair and waiting states, compared independently.
states=[]
d=create()
d.apply(T(0),'reserve',dict(key='loan',person='P',target='K',start=T(0),end=T(10)))
d.apply(T(0),'checkout',dict(key='loan'))
states.append(('expected-return',copy.deepcopy(d)))
d.apply(T(3),'return',dict(key='loan',serial='A'))
states.append(('partial-return-cleaning',copy.deepcopy(d)))
d.apply(T(4),'return',dict(key='loan',serial='B',damage='bent'))
states.append(('repair-unknown',copy.deepcopy(d)))
d.apply(T(4),'reserve',dict(key='wait',person='W',target='K',start=T(15),end=T(40),wait=True))
states.append(('waiting-does-not-occupy',copy.deepcopy(d)))
d.apply(T(4),'repair',dict(serial='B'))
states.append(('repair-promotes',copy.deepcopy(d)))
d.apply(T(10),'tick',{})
states.append(('overdue-unknown',copy.deepcopy(d)))
d.apply(T(12),'return',dict(key='loan',serial='C'))
states.append(('closed-and-promoted',copy.deepcopy(d)))
state_results=[]
for name,d in states:
    for target in ('A','B','C','K'):
        for duration in (1,3,12):
            lo=d.clock; hi=base+50
            expected=physical_starts(d,target,duration,lo,hi)
            result=d.find_slot(target,duration,label(lo),label(hi))
            actual=[x for span in result['start_ranges'] for x in range(minute(span['first']),minute(span['last'])+1)]
            assert actual==expected,(name,target,duration,result,expected)
            state_results.append(dict(state=name,target=target,duration=duration,expected=[label(x) for x in expected],actual=result))
(HERE/'minute-oracle.json').write_text(json.dumps(dict(cases=cases,custody_cases=state_results),ensure_ascii=False,indent=2)+'\n')

# Real CLI in a directory containing only the four application modules.
portable=HERE/'portable'
portable.mkdir(exist_ok=True)
for name in ('counter.py','planner.py','desk.py','journal.py'): shutil.copyfile(PROJECT/name,portable/name)
db=HERE/'live.sqlite'
def argv(args, at=0, database=None):
    return [sys.executable,portable/'desk.py','--db',database or db,*(['--at',T(at)] if at is not None else []),*args]
def cli(*args,at=0,expected=0,database=None):
    return command(argv(args,at,database),expected,cwd=portable)
for s,c in zip('AB',[5,2]): cli('asset',s,'--clean',str(c))
cli('kit','K','A','B')
cli('reserve','prior','P','A',T(10),T(20))
cli('reserve','later','P','B',T(40),T(50))
q=cli('find-slot','K','10',T(0),T(70),at=None)
assert q['earliest']==dict(start=T(25),end=T(35))
cli('plan','shoot','K','10',T(0),T(70))
saved1=cli('show-plan','shoot',at=None)
cli('asset','unrelated')
cli('book-plan','shoot','1','adopted','记者')
assert cli('show-plan','shoot',at=None)==saved1
history=cli('audit',at=None)
cli('book-plan','shoot','1','collision','X',at=2,expected=2)
assert cli('audit',at=None)==history
assert cli('report',at=None)['at']==T(0)
cli('plan','shoot','B','4',T(0),T(70),'--revision','1')
saved2=cli('show-plan','shoot',at=None)
assert saved2['revision']==2 and saved2['result']['target']=='B'
history=cli('audit',at=None)
cli('book-plan','shoot','1','stale','X',at=3,expected=2)
cli('plan','shoot','A','0',T(0),T(70),'--revision','2',expected=2)
cli('plan','shoot','A','4',T(0),T(70),'--revision','1',expected=2)
assert cli('audit',at=None)==history

def race(args_list):
    started=now()
    procs=[subprocess.Popen([str(x) for x in argv(args)],cwd=portable,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for args in args_list]
    rows=[]
    for args,p in zip(args_list,procs):
        out,err=p.communicate(timeout=30)
        row=dict(argv=[str(x) for x in argv(args)],cwd=str(portable),started=started,ended=now(),
                 exit_code=p.returncode,stdout=out,stderr=err,concurrent_group=len(log))
        rows.append(row)
    log.extend(rows)
    (HERE/'commands.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
    assert sorted(r['exit_code'] for r in rows)==[0,2],rows
    return rows

race([['plan','shoot','A','3',T(0),T(70),'--revision','2'],
      ['plan','shoot','B','4',T(0),T(70),'--revision','2']])
saved3=cli('show-plan','shoot',at=None)
assert saved3['revision']==3
race([['book-plan','shoot','3','winner-a','Anna'],['book-plan','shoot','3','winner-b','Bao']])
report=cli('report',at=None)
assert sum(k.startswith('winner-') for k in report['bookings'])==1
audit=cli('audit',at=None)
backup=HERE/'backup.json'
cli('export',str(backup),at=None)
backup_bytes=backup.read_bytes()
cli('export',str(backup),at=None,expected=2)
assert backup.read_bytes()==backup_bytes
restored=HERE/'restored.sqlite'
cli('import',str(backup),at=None,database=restored)
assert cli('audit',at=None,database=restored)==audit
assert cli('report',at=None,database=restored)==report
assert cli('show-plan','shoot',at=None,database=restored)==saved3
bad=json.loads(backup_bytes)
plan=next(r for r in bad['records'] if r['op']=='plan')
plan['events'][0]['result']['earliest']['start']=T(1)
tampered=HERE/'tampered-plan.json'; tampered.write_text(json.dumps(bad))
bad_db=HERE/'tampered.sqlite'
cli('import',str(tampered),at=None,database=bad_db,expected=2)
assert cli('audit',at=None,database=bad_db)==[]
# Old-format records that predate the plan API really restore into a fresh process.
legacy=dict(format='asset-turn/1',records=json.loads(backup_bytes)['records'][:5])
(HERE/'legacy.json').write_text(json.dumps(legacy))
cli('import',str(HERE/'legacy.json'),at=None,database=HERE/'legacy.sqlite')
assert len(cli('audit',at=None,database=HERE/'legacy.sqlite'))==5

# New CLI unknown and invalid-input boundaries with explicit rollback.
cli('quarantine','A','awaiting repair')
unknown=cli('find-slot','K','1',T(0),T(70),at=None)
assert unknown['status']=='unknown' and unknown['earliest'] is None
history=cli('audit',at=None)
cli('plan','unknown','K','1',T(0),T(70))
no_slot=cli('show-plan','unknown',at=None)
cli('book-plan','unknown','1','bad','P',at=1,expected=2)
assert cli('show-plan','unknown',at=None)==no_slot
assert len(cli('audit',at=None))==len(history)+1
cli('find-slot','K','1',T(0),T(70),at=1,expected=2)
cli('find-slot','K','1','2034-06-01T08:00:01Z',T(70),at=None,expected=2)
cli('find-slot','K','71',T(0),T(70),at=None)

command([sys.executable,'-m','unittest','discover','-s','tests','-v'])
command([sys.executable,'examples/demo.py'])
command([sys.executable,'examples/planning.py'])
summary=dict(reviewer='/root/review_ops',implementation_participation=False,completed=now(),
             minute_calendar_cases=len(cases),custody_cases=len(state_results),
             cli_commands=len(log)-3,command_count=len(log),
             assertion_failures=0,concurrent_races=2,
             isolated_runtime_modules=sorted(p.name for p in portable.glob('*.py')),
             fresh_process_reopen=True,backup_restore_audit_and_state_equal=True,
             invalid_input_rollbacks=True,forged_derived_plan_rejected=True,
             outcome='pass')
(HERE/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
