from pathlib import Path
from tempfile import TemporaryDirectory
import json,random,subprocess,sys
rng=random.Random(20071202)
def step(a,b):
    ring={(0,1),(1,3),(3,2),(2,0)}
    return int((a,b) in ring)-int((b,a) in ring)
def oracle(events,windows):
    # Clocked simulation with event and resume ordered explicitly on each microsecond.
    supplied=dict(events)
    level=served=events[0][1]
    direct=observed=reads=coalesced=0
    pending=False
    info=[]
    active=None
    for time in range(1+max(events[-1][0],max(e for s,e in windows))):
        for s,e in windows:
            if time==s: active=(s,e);before=level;changes=0
        if supplied.get(time,level)!=level:
            update=supplied[time]
            direct+=step(level,update)
            level=update
            if active is None:
                observed+=step(served,level);served=level;reads+=1
            else:
                coalesced+=int(pending);pending=True;changes+=1
        if active and time==active[1]:
            if pending:
                observed+=step(served,level);served=level;reads+=1
            info.append((active[0],active[1],changes,int(pending),f"{before:02b}",f"{level:02b}",observed,direct))
            active=None;pending=False
    return [observed,direct,reads,coalesced,info]
with TemporaryDirectory() as td:
    cap=Path(td)/"case.csv"
    cases=[([(0,0),(2,1),(3,3),(4,2),(5,0)],[(2,5)]), ([(0,3),(1,3),(2,3),(4,3)],[(0,2),(3,9)])]
    for n in range(45):
        events=[(0,rng.randrange(4))]
        for t in range(1,31):
            if rng.random()<.55: events.append((t,rng.randrange(4)))
        a,b,c,d=sorted(rng.sample(range(37),4))
        cases.append((events,[(a,b),(c,d)]))
    for n,(events,windows) in enumerate(cases):
        cap.write_text("time_us,A,B\n"+"".join(f"{t},{v>>1},{v&1}\n" for t,v in events))
        args=[sys.executable,"-B","detentbench.py","capture",str(cap),"--periods","4","--json"]
        for s,e in reversed(windows): args+=["--blackout",f"{s}:{e}"]
        r=json.loads(subprocess.check_output(args))["interrupt"]
        expected=oracle(events,windows)
        keys=["start_us","resume_us","changes","service_reads","before_ab","at_resume_ab","observed_edges","reference_edges"]
        measured=[r["observed_edges"],r["reference_edges"],r["service_reads"],r["coalesced_changes"],[tuple(w[k] for k in keys) for w in r["windows"]]]
        assert expected==measured and r["truth_edges"] is None,(expected,measured)
        if n<2: print("explicit boundary case",n,measured)
    print("agreed with clock-by-clock oracle:",len(cases),"capture cases, seed 20071202")
    reject=subprocess.run([sys.executable,"detentbench.py","capture",str(cap),"--blackout","1:4","--blackout","4:8"],capture_output=True,text=True)
    assert reject.returncode==2
    print("touching windows",reject.returncode,reject.stderr.splitlines()[-1])
