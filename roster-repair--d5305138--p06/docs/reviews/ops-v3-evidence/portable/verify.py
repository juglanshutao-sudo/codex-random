"""Independent completed-schedule audit. Shares input parsing only."""
from roster import prepare


def audit(p, assignment):
    times = prepare(p)
    if not isinstance(assignment, dict):
        return ['assignment must be an object'], None
    errors = []
    workers = {e['id']: e for e in p['employees']}
    duties = {name: [] for name in workers}
    if set(assignment) != set(times):
        errors.append('assignment must cover exactly the requested seat IDs')
    for s in p['slots']:
        sid = s['id']
        name = assignment.get(sid)
        if not isinstance(name,str) or name not in workers:
            errors.append(f'{sid}: missing or unknown employee')
            continue
        worker = workers[name]
        if sid not in worker['available'] or s['skill'] not in worker['skills']:
            errors.append(f'{sid}: {name} unavailable or unqualified')
        if sid in p['locked'] and name != p['baseline'][sid]:
            errors.append(f'{sid}: locked identity changed')
        duties[name].append(sid)
    for name, ids in duties.items():
        days = sorted({times[s][0].date().toordinal() for s in ids})
        if len(days) != len(ids):
            errors.append(f'{name}: multiple seats on same start day')
        span = p['max_consecutive']
        if any(days[i+span]-days[i] == span for i in range(len(days)-span)):
            errors.append(f'{name}: consecutive-day limit exceeded')
        ordered = sorted(ids,key=times.get)
        for pos,a in enumerate(ordered):
            for b in ordered[pos+1:]:
                if (times[b][0]-times[a][1]).total_seconds() < p['rest_minutes']*60:
                    errors.append(f'{name}: rest/overlap {a} to {b}')
    if errors:
        return errors,None
    return [],[sum(assignment[s]!=n for s,n in p['baseline'].items()),
               sum(len(group)**2 for group in duties.values())]
