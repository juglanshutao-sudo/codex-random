"""Exhaustive reference scorer; intentionally no production imports."""
from collections import Counter
from datetime import datetime
from itertools import combinations, product


def enumerate_prefixes(p):
    slots = sorted(p['slots'],key=lambda s:(s['start'],s['id']))
    employees = {e['id']:e for e in p['employees']}
    times = [(datetime.fromisoformat(s['start']),datetime.fromisoformat(s['end'])) for s in slots]
    best = {}
    for depth in range(len(slots)+1):
        for assignment in product(employees, repeat=depth):
            valid = True
            for i,n in enumerate(assignment):
                s=slots[i]
                e=employees[n]
                sid=s['id']
                if (s['skill'] not in e['skills'] or sid not in e['available']
                        or (sid in p['locked'] and n!=p['baseline'][sid])):
                    valid=False
                    break
            if not valid:
                continue
            for n in set(assignment):
                ix=[i for i,a in enumerate(assignment) if a==n]
                days={times[i][0].date().toordinal() for i in ix}
                if len(days)!=len(ix) or any(all(d+k in days for k in range(p['max_consecutive']+1)) for d in days):
                    valid=False
                    break
                if any((times[j][0]-times[i][1]).total_seconds() < p['rest_minutes']*60 for i,j in combinations(ix,2)):
                    valid=False
                    break
            if not valid:
                continue
            best[assignment]=None
            if depth==len(slots):
                changes=sum(n!=p['baseline'].get(s['id'],n) for n,s in zip(assignment,slots))
                objective=(changes,sum(c*c for c in Counter(assignment).values()))
                for k in range(depth+1):
                    prefix=assignment[:k]
                    if best[prefix] is None or objective<best[prefix]:
                        best[prefix]=objective
    return best
