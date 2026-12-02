"""Exercise the documented CLI; discrete-time queue oracle is independent."""
import csv
import subprocess
import sys
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

jobs = [(1,2,0,1,0),(2,3,0,2,0),(3,2,1,2,0),(3,3,0,2,1),
        (3,1,0,1,1),(4,7,1,2,1),(12,1,2,0,1)]
with TemporaryDirectory() as d:
    root = Path(d)
    trace = root / 'jobs.csv'
    header = 'arrival,service,a,b,tie\n'
    trace.write_text(header + ''.join(','.join(map(str, j))+'\n' for j in jobs))
    cmd = [sys.executable,'-B','lab.py','replay',str(trace),'--servers','3','--period','3','--out',d]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    for policy in ('random','fresh','stale'):
        q = [deque() for _ in range(3)]
        rows = iter(csv.DictReader((root/(policy+'.csv')).open()))
        choices = []
        for t in range(13):
            for queue in q:
                if queue:
                    queue[0] -= 1
                    if queue[0] == 0:
                        queue.popleft()
            if t % 3 == 0:
                board = list(map(len, q))
            for at, service, a, b, tie in jobs:
                if at != t:
                    continue
                state = list(map(len,q)) if policy == 'fresh' else board
                s = (a if policy == 'random' or state[a] < state[b] else b
                     if state[a] > state[b] else (a,b)[tie])
                row = next(rows)
                assert [int(row[x]) for x in ('server','true_a','true_b')] == [s,len(q[a]),len(q[b])]
                assert float(row['wait']) == sum(q[s])
                q[s].append(service)
                choices.append(s)
        print(policy, choices)
    trace.write_text(header + '100000000000.000001,1,0,1,0\n100000000000.000002,1,0,1,1\n')
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    print('large timestamps exported', [r['arrival'] for r in csv.DictReader((root/'stale.csv').open())])
    trace.write_text(header + '1.00000000000000000000000000001,1,0,1,0\n')
    p = subprocess.run(cmd,capture_output=True,text=True)
    print('invalid sub-tick exit',p.returncode,p.stderr.strip())
