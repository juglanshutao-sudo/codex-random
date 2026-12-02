"""A half-beat clock oracle for three different-length sections and rapid requests."""
import csv
import random
import sys
from fractions import Fraction as F
from itertools import groupby
from cueweave import rehearse

# The oracle uses integer half-beats throughout, searches forward one tick at a
# time and advances the transport even on ticks when nothing happens.
LOOPS={'P':16,'A':10,'D':8}
PICKUPS={'P':0,'A':3,'D':1}
GATES={('P','A'):{0,8},('P','D'):{0},('A','D'):{2,8},('A','P'):{0},('D','P'):{0}}


def reference(commands, ticks):
    current='P'
    epoch=0
    waiting=None
    locked=None
    deferred=None
    entries=[(0,'P',0)]
    locks=[]
    by_tick={at:list(rows) for at,rows in groupby(commands,key=lambda r:r[0])}
    for t in range(ticks):
        incoming=by_tick.get(t,[])[:]
        if locked and locked[0]==t:
            _,current,i=locked
            entries.append((t,current,i))
            epoch=t
            locked=None
            if deferred:
                incoming.insert(0,deferred)
                deferred=None
        for command in incoming:
            _,target,i=command
            if locked:
                deferred=command
                continue
            if waiting and target==waiting[2]:
                continue
            waiting=None
            if (current,target) in GATES:
                entry=t+PICKUPS[target]
                while (entry-epoch)%LOOPS[current] not in GATES[current,target]:
                    entry+=1
                waiting=entry-PICKUPS[target],entry,target,i
        if waiting and waiting[0]==t:
            _,entry,target,i=waiting
            locks.append((t,target,i))
            waiting=None
            if entry==t:
                current,epoch=target,t
                entries.append((t,current,i))
            else:
                locked=entry,target,i
    return entries,locks


def run(seed):
    rng=random.Random(seed)
    score={'title':'oracle','start':'P','bpm':120,'sections':{},'routes':{}}
    for k in LOOPS:
        score['sections'][k]={'length':str(F(LOOPS[k],2)),'pickup':str(F(PICKUPS[k],2)),'notes':[]}
    for (a,b),gates in GATES.items():
        score['routes'].setdefault(a,{})[b]=[str(F(g,2)) for g in sorted(gates)]
    mismatch=total_requests=total_locks=0
    for _ in range(320):
        ticks=rng.randint(3,48)
        events=sorted([(rng.randrange(ticks),rng.choice('PAD')) for _ in range(rng.randint(0,26))],key=lambda r:r[0])
        commands=[(at,d,i) for i,(at,d) in enumerate(events,1)]
        entries,locks=reference(commands,ticks)
        trace={'end':str(F(ticks,2)),'requests':[[str(F(t,2)),dest] for t,dest,i in commands]}
        log=rehearse(score,trace)['log']
        actual_entries=[(x['at']*2,x['section'],x['request']) for x in log if x['kind']=='enter']
        actual_locks=[(x['at']*2,x['target'],x['request']) for x in log if x['kind']=='lock']
        if (actual_entries,actual_locks)!=(entries,locks):
            raise AssertionError((commands,entries,actual_entries,locks,actual_locks))
        total_requests+=len(commands)
        total_locks+=len(locks)
    return [seed,320,total_requests,total_locks,mismatch]


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['seed','traces','requests','locked_pickups_or_entries','mismatches'])
    for number in [19,27,48,71,84,106]:
        out.writerow(run(number))
