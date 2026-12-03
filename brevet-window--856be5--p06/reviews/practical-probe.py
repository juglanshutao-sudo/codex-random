"""Independent enumeration of cross-station overlaps through the ZIP interface."""
from collections import defaultdict
import csv, io, itertools, json, subprocess, sys, tempfile, zipfile
from datetime import datetime, timedelta
from pathlib import Path
root=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    route=list(csv.DictReader((root/'examples/route.csv').open()))
    for row in route:
        if row['id']=='LAKE':row['timezone']='America/Chicago'
    with (tmp/'route.csv').open('w') as out:
        wr=csv.DictWriter(out,fieldnames=route[0]);wr.writeheader();wr.writerows(route)
    shifts=[('MILL','07:00-04:00','09:00-04:00','Sam','water'),
            ('MILL','07:15-04:00','08:45-04:00','Sam','stamp'),
            ('LAKE','06:30-05:00','07:30-05:00','Sam','help'),
            ('RIDGE','08:30-04:00','09:00-04:00','Sam','close'),
            ('RIDGE','09:00-04:00','09:15-04:00','Sam','clean'),
            ('LAKE','06:30-05:00','08:00-05:00','Alex','drinks')]
    manual=defaultdict(set)
    with (tmp/'shifts.csv').open('w') as out:
        w=csv.writer(out); w.writerow(['station','from','until','lead','service'])
        for s,a,b,lead,task in shifts:
            a='2026-07-06T'+a;b='2026-07-06T'+b
            w.writerow((s,a,b,lead,task))
            at,end=datetime.fromisoformat(a),datetime.fromisoformat(b)
            while at<end:
                manual[lead,s].add(at.timestamp());at+=timedelta(minutes=1)
    res=subprocess.run([sys.executable,'-B','main.py','examples/event.json',str(tmp/'route.csv'),'--shifts',str(tmp/'shifts.csv'),'--out',str(tmp/'w.zip')],cwd=root,text=True,capture_output=True)
    assert res.returncode==0,res.stderr
    with zipfile.ZipFile(tmp/'w.zip') as z:
        assert z.testzip() is None
        rows=list(csv.DictReader(io.StringIO(z.read('staff-conflicts.csv').decode())))
        duty=list(csv.DictReader(io.StringIO(z.read('duty.csv').decode())))
    expected={}
    for ((l,s),v),((m,t),n) in itertools.combinations(manual.items(),2):
        times=v&n
        if l==m and times:expected[l,*sorted((s,t))]=len(times)
    actual=defaultdict(int)
    for row in rows:
        key=row['lead'],*sorted([row['station_a'],row['station_b']])
        actual[key]+=int(row['overlap_minutes'])
        print('Conflict',row)
    print('Expected unique-minute totals',expected,'; actual',dict(actual))
    assert dict(actual)==expected and len(rows)==2
    print('Duty rows preserved',len(duty)); assert len(duty)==len(shifts)
    assert {(r['station'],r['service']) for r in duty}=={(r[0],r[4]) for r in shifts}
    print('Cross-timezone overlap, duplicate services, third station, boundary handoff and distinct lead passed.')
