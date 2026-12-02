"""Deterministic bounded roster repair, Python standard library."""
from datetime import datetime
from time import monotonic
from relaxation import evaluate
import math
import re


def names(value, field):
    if not isinstance(value, list) or any(not isinstance(v, str) or not v for v in value) or len(value) != len(set(value)):
        raise ValueError(f'{field} must be a list of unique nonempty names')
    return set(value)


def prepare(p):
    if not isinstance(p, dict):
        raise ValueError('session must be an object')
    for key in ('employees', 'slots'):
        if not isinstance(p.get(key), list) or not p[key] or any(not isinstance(r, dict) for r in p[key]):
            raise ValueError(f'{key} must be a nonempty array of objects')
    emp = names([e.get('id') for e in p['employees']], 'employee IDs')
    seats = names([s.get('id') for s in p['slots']], 'slot IDs')
    if len(seats) > 365:
        raise ValueError('up to 365 seats per session')
    for e in p['employees']:
        names(e.get('skills'), 'skills')
        if names(e.get('available'), 'available') - seats:
            raise ValueError(f"unknown seat in availability of {e['id']}")
    times = {}
    for s in p['slots']:
        if not isinstance(s.get('skill'), str) or not s['skill']:
            raise ValueError('missing slot skill')
        pair = []
        for key in ('start','end'):
            v = s.get(key)
            if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', v):
                raise ValueError(f"{s['id']} {key}: expected YYYY-MM-DDTHH:MM")
            pair.append(datetime.fromisoformat(v))
        if pair[1] <= pair[0]:
            raise ValueError(f"{s['id']}: end must follow start")
        times[s['id']] = tuple(pair)
    base = p.get('baseline')
    if not isinstance(base,dict) or set(base)-seats or any(not isinstance(n,str) or n not in emp for n in base.values()):
        raise ValueError('baseline must map known seats to known employees')
    if names(p.get('locked'), 'locked') - set(base):
        raise ValueError('locked seats require a baseline')
    for k, minimum in [('rest_minutes',0),('max_consecutive',1)]:
        if type(p.get(k)) is not int or p[k]<minimum:
            raise ValueError(f'{k} must be an integer >= {minimum}')
    return times


def rejection(e, slot, history, times, base, locks, p):
    n, sid = e['id'], slot['id']
    start = times[sid][0]
    if sid in locks and base[sid]!=n:
        return 'locked to ' + base[sid]
    if slot['skill'] not in e['skills']:
        return 'missing skill ' + slot['skill']
    if sid not in e['available']:
        return 'unavailable'
    h = history[n]
    if h:
        prev, streak = h[-1]
        days = (start.date()-times[prev][0].date()).days
        if not days:
            return 'same start day as ' + prev
        if (start-times[prev][1]).total_seconds() < 60*p['rest_minutes']:
            return 'overlap or insufficient rest after ' + prev
        if days==1 and streak>=p['max_consecutive']:
            return 'consecutive-day limit after ' + prev
    return None


def solve(p, nodes=200000, seconds=None):
    times = prepare(p)
    if type(nodes) is not int or nodes < 0 or (seconds is not None and (not math.isfinite(seconds) or seconds < 0)):
        raise ValueError('budgets must be finite and nonnegative')
    deadline = None if seconds is None else monotonic() + seconds
    slots = sorted(p['slots'],key=lambda s:(times[s['id']][0],s['id']))
    workers = sorted(p['employees'],key=lambda e:e['id'])
    history = {e['id']:[] for e in workers}
    current, best, score, witness = {}, None, None, None
    visited, stopped = 0, False
    base, locks = p['baseline'], set(p['locked'])

    def reject(e, slot):
        return rejection(e, slot, history, times, base, locks, p)

    def visit(i, changes, squares):
        nonlocal visited, stopped, best, score, witness
        if visited>=nodes or (deadline is not None and monotonic()>=deadline):
            stopped = True
            return
        visited += 1
        if score and (changes,squares+len(slots)-i)>=score:
            return
        if i==len(slots):
            best,score = dict(current),(changes,squares)
            return
        lower, conflict = evaluate(slots[i:], workers, history, times, base, changes, reject)
        if deadline is not None and monotonic() >= deadline:
            stopped = True
            return
        if conflict is not None:
            if witness is None:
                witness = dict(conflict, partial=dict(current))
            return
        if score is not None and lower >= score:
            return
        slot=slots[i]
        sid=slot['id']
        excluded={}
        for e in sorted(workers,key=lambda e:(base.get(sid)!=e['id'],len(history[e['id']]),e['id'])):
            n=e['id']
            reason=reject(e, slot)
            if reason:
                excluded[n]=reason
                continue
            h=history[n]
            streak=1
            if h and (times[sid][0].date()-times[h[-1][0]][0].date()).days==1:
                streak+=h[-1][1]
            current[sid]=n
            delta=2*len(h)+1
            h.append((sid,streak))
            visit(i+1,changes+int(sid in base and base[sid]!=n),squares+delta)
            h.pop()
            del current[sid]
            if stopped:
                return
        if len(excluded)==len(workers) and witness is None:
            witness=dict(slot=sid,partial=dict(current),exclusions=excluded)

    visit(0,0,0)
    status='unknown' if stopped else ('optimal' if best is not None else 'infeasible')
    return dict(status=status,nodes=visited,assignment=best,objective=list(score) if score else None,
                dead_end=witness if best is None else None)
