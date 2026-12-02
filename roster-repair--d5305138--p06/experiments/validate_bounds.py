"""Exercise the actual production bound against an independently computed table."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from random import Random

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.prefix_oracle import enumerate_prefixes
from roster import rejection, solve
from relaxation import evaluate


def cases():
    rng=Random(619222)
    for i in range(100):
        slots=[]
        for j in range(3+i%3):
            start=datetime(2032,1,1)+timedelta(days=rng.randrange(4),hours=rng.choice([0,8,20]))
            end=start+timedelta(hours=rng.choice([2,8,16]))
            slots.append(dict(id=str(j),skill=rng.choice('xy'),start=start.isoformat(timespec='minutes'),end=end.isoformat(timespec='minutes')))
        ids=[s['id'] for s in slots]
        employees=[dict(id=n,skills=[k for k in 'xy' if rng.random()<.87],available=[s for s in ids if rng.random()<.84]) for n in 'ABC']
        baseline={s:rng.choice('ABC') for s in ids if rng.random()<.8}
        yield dict(employees=employees,slots=slots,baseline=baseline,locked=[s for s in baseline if rng.random()<.2],
                   max_consecutive=rng.choice([1,2,4]),rest_minutes=rng.choice([0,480,720]))
    slots=[dict(id=str(i),skill='x',start=f'2032-01-0{i}T08:00',end=f'2032-01-0{i}T12:00') for i in range(1,5)]
    yield dict(employees=[dict(id=n,skills=['x'],available=[s['id'] for s in slots]) for n in 'ABC'],
               slots=slots,baseline={s['id']:'A' for s in slots},locked=[],max_consecutive=4,rest_minutes=480)


def run():
    summary=dict(cases=0,feasible_cases=0,prefixes=0,completable=0,impossible_detected=0,impossible_undetected=0)
    for case in cases():
        slots=sorted(case['slots'],key=lambda s:(s['start'],s['id']))
        times={s['id']:(datetime.fromisoformat(s['start']),datetime.fromisoformat(s['end'])) for s in slots}
        workers=case['employees']
        best=enumerate_prefixes(case)
        result=solve(case)
        expected=best[()]
        assert result['objective']==(list(expected) if expected is not None else None)
        assert result['status']==('optimal' if expected is not None else 'infeasible')
        summary['cases']+=1
        summary['feasible_cases']+=expected is not None
        for prefix, optimum in best.items():
            history={e['id']:[] for e in workers}
            changes=0
            for s,n in zip(slots,prefix):
                sid=s['id']
                h=history[n]
                streak=1
                if h and (times[sid][0].date()-times[h[-1][0]][0].date()).days==1:
                    streak=h[-1][1]+1
                h.append((sid,streak))
                changes+=n!=case['baseline'].get(sid,n)
            def reject(e,s):
                return rejection(e,s,history,times,case['baseline'],case['locked'],case)
            b,c=evaluate(slots[len(prefix):],workers,history,times,case['baseline'],changes,reject)
            summary['prefixes']+=1
            if optimum is not None:
                assert c is None and b[0]<=optimum[0] and b[1]<=optimum[1],(prefix,b,c,optimum)
                summary['completable']+=1
            else:
                summary['impossible_detected' if c else 'impossible_undetected']+=1
    assert expected==(0,16)
    return summary


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
