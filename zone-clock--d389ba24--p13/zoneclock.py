"""Exact, finite-horizon dense-time reachability with rational witnesses."""
import argparse
from collections import Counter, deque
from fractions import Fraction
import json
import sys

import dbm


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError(f"expected fields {required}, optional {optional}")


def names(xs):
    return isinstance(xs, list) and all(isinstance(x, str) and x for x in xs) and len(set(xs)) == len(xs)


class Model:
    def __init__(self, data):
        fields(data, ('horizon', 'clocks', 'locations', 'edges', 'initial'))
        clocks = data['clocks']
        if not names(clocks) or {'0', '@time'} & set(clocks):
            raise ValueError('clocks must be unique names excluding 0 and @time')
        self.clocks = ['0', '@time', *clocks]
        self.horizon = data['horizon']
        if type(self.horizon) is not int or self.horizon < 0:
            raise ValueError('horizon must be a nonnegative integer')
        locs = data['locations']
        self.start = data['initial']
        if not isinstance(locs, dict) or not names(list(locs)) or self.start not in locs:
            raise ValueError('invalid locations or initial location')
        self.inv = {loc: self.constraints(rows) + [(1, 0, (self.horizon, True))]
                    for loc, rows in locs.items()}
        self.edges = {loc: [] for loc in locs}
        self.by_id = {}
        if not isinstance(data['edges'], list):
            raise ValueError('expected edges array')
        for edge in data['edges']:
            fields(edge, ('id', 'from', 'to'), ('guard', 'reset'))
            key, src, dst = (edge[k] for k in ('id', 'from', 'to'))
            if not isinstance(key, str) or not key or key in self.by_id or src not in locs or dst not in locs:
                raise ValueError('invalid edge ID or endpoint')
            resets = edge.get('reset', [])
            if not names(resets) or set(resets) - set(clocks):
                raise ValueError('invalid resets')
            self.by_id[key] = (src, dst, self.constraints(edge.get('guard', [])),
                               {self.clocks.index(x) for x in resets})
            self.edges[src].append(key)

    def constraints(self, rows):
        if not isinstance(rows, list):
            raise ValueError('expected constraint array')
        result = []
        for row in rows:
            if not isinstance(row, list) or len(row) != 4:
                raise ValueError('constraint must be [x,y,"<" or "<=",integer]')
            x, y, op, c = row
            if x not in self.clocks or y not in self.clocks or op not in ('<','<=') or type(c) is not int:
                raise ValueError(f'invalid clock constraint: {row}')
            result.append((self.clocks.index(x), self.clocks.index(y), (c, op == '<=')))
        return result


def timed_witness(model, path):
    """Encode an entire path using only event times, then find a feasible potential."""
    edges = []
    origins = [0] * len(model.clocks)
    def impose(rows, now):
        # x(now)=now - last_reset(x); the constant-zero clock resets at 'now'.
        origins[0] = now
        for x, y, bound in rows:
            edges.append((origins[x], origins[y], bound))
    impose(model.inv[model.start], 0)
    for now, key in enumerate(path, 1):
        src, dst, guard, resets = model.by_id[key]
        edges.append((now, now-1, dbm.ZERO))  # previous time <= current time
        impose(model.inv[src] + guard, now)
        for clock in resets:
            origins[clock] = now
        impose(model.inv[dst], now)
    n = len(path) + 1
    scale = n + 1
    # Every simple cycle has <= n edges. An integer positive cycle retains
    # positive weight after charging each strict edge one scaled tick.
    times = [0] * n
    for _ in range(n):
        changed = False
        for a, b, (c, closed) in edges:
            upper = times[a] + c * scale - int(not closed)
            if upper < times[b]:
                times[b] = upper
                changed = True
        if not changed:
            break
    else:
        raise RuntimeError('inconsistent symbolic witness')
    return [{'edge': key, 'time': str(Fraction(t - times[0], scale))}
            for key, t in zip(path, times[1:])]


def replay(model, steps, goal):
    if not isinstance(steps, list):
        raise ValueError('trace must be an array')
    values = [Fraction(0)] * len(model.clocks)
    def verify(rows):
        for x, y, (c, inclusive) in rows:
            diff = values[x] - values[y]
            if diff > c or (diff == c and not inclusive):
                raise ValueError(f'clock constraint failed at {loc}: {model.clocks[x]}-{model.clocks[y]}')
    loc = model.start
    verify(model.inv[loc])
    for step in steps:
        fields(step, ('edge', 'time'))
        src, dst, guard, resets = model.by_id[step['edge']]
        if not isinstance(step['time'], str):
            raise ValueError('time must be an integer or rational string')
        t = Fraction(step['time'])
        delay = t - values[1]
        if delay < 0 or loc != src:
            raise ValueError('edge discontinuity or clock reversal')
        values = [Fraction(0)] + [v + delay for v in values[1:]]
        verify(model.inv[loc] + guard)
        for x in resets:
            values[x] = Fraction(0)
        loc = dst
        verify(model.inv[loc])
    if loc != goal:
        raise ValueError(f'trace ended in {loc} instead of {goal}')
    return dict(zip(model.clocks[1:], map(str, values[1:])))


def check_reachable_report(model, report, goal):
    if report.get('status') != 'reachable' or report.get('goal') != goal:
        raise ValueError('report has different goal or status')
    actual = replay(model, report['trace'], goal)
    claimed = report['final_clocks']
    if not isinstance(claimed, dict) or set(actual) != set(claimed):
        raise ValueError('final_clocks must contain exactly the model clocks and @time')
    for clock, value in claimed.items():
        if not isinstance(value, str) or Fraction(value) != Fraction(actual[clock]):
            raise ValueError(f'final_clocks disagrees with replay at {clock}')
    return {'status':'verified', 'checked':'trace and final_clocks', 'final_clocks':actual}


def search(model, goal, budget, certificate=False):
    if goal not in model.inv or budget < 1:
        raise ValueError('unknown goal or state budget < 1')
    seen = {s: [] for s in model.inv}
    blocks = Counter()
    root = dbm.intersect(dbm.point(len(model.clocks)), model.inv[model.start])
    if root is None:
        result = {'status':'unreachable', 'goal':goal, 'reason':'empty initial invariant'}
        if certificate:
            result['cover'] = encode_cover(seen)
        return result
    root = dbm.future(root, model.inv[model.start])
    seen[model.start].append(root)
    queue = deque([(model.start, root, ())])
    explored = 0
    while queue:
        if explored == budget:
            return {'status':'unknown', 'goal':goal, 'reason':'state budget', 'explored':explored}
        state, zone, path = queue.popleft()
        explored += 1
        if state == goal:
            witness = timed_witness(model, path)
            return {'status':'reachable', 'goal':goal, 'explored':explored,
                    'trace':witness, 'final_clocks':replay(model, witness, goal)}
        for key in model.edges[state]:
            _, dst, guard, resets = model.by_id[key]
            hit = dbm.intersect(zone, guard)
            if hit is None:
                blocks[f'{key}: empty guard intersection'] += 1
                continue
            entered = dbm.intersect(dbm.reset(hit, resets), model.inv[dst])
            if entered is None:
                blocks[f'{key}: target invariant after reset'] += 1
                continue
            nxt = dbm.future(entered, model.inv[dst])
            if not any(dbm.included(nxt, old) for old in seen[dst]):
                seen[dst].append(nxt)
                queue.append((dst, nxt, path + (key,)))
    result = {'status':'unreachable', 'goal':goal, 'explored':explored,
              'zones':{k:len(v) for k,v in seen.items()}, 'blocked_attempts':dict(blocks)}
    if certificate:
        result['cover'] = encode_cover(seen)
    return result


def encode_cover(seen):
    # At a finite horizon every attainable clock difference is bounded.
    return {loc:[[[[bound, inclusive] for bound, inclusive in row] for row in zone]
                 for zone in zones] for loc,zones in seen.items()}


def decode_zone(raw, size):
    if not isinstance(raw, list) or len(raw) != size:
        raise ValueError('invalid cover matrix height')
    zone = []
    for row in raw:
        if not isinstance(row, list) or len(row) != size:
            raise ValueError('invalid cover matrix width')
        for cell in row:
            if (not isinstance(cell,list) or len(cell) != 2 or type(cell[0]) is not int
                    or type(cell[1]) is not bool):
                raise ValueError('invalid cover matrix bound')
        zone.append(list(map(tuple,row)))
    if any(zone[i][i] != dbm.ZERO for i in range(size)) or dbm.intersect(zone, []) != zone:
        raise ValueError('cover requires consistent closed matrices')
    return zone


def verify_cover(model, report, goal):
    # Check an inductive invariant. No graph traversal, memoization or path
    # reconstruction from search is trusted here.
    raw = report['cover']
    if (goal not in model.inv or report.get('status') != 'unreachable' or report.get('goal') != goal
            or not isinstance(raw,dict) or raw.keys() != model.inv.keys() or raw[goal] != []):
        raise ValueError('incorrect goal, verdict or location set in cover')
    zones = {}
    for loc, items in raw.items():
        if not isinstance(items,list):
            raise ValueError('expected a list of zones')
        zones[loc] = [decode_zone(z, len(model.clocks)) for z in items]
    def require_covered(loc, zone, why):
        if zone is not None and not any(dbm.included(zone, z) for z in zones[loc]):
            raise ValueError(f'cover fails at {loc}: {why}')
    start = dbm.intersect(dbm.point(len(model.clocks)), model.inv[model.start])
    require_covered(model.start, start, 'initial state')
    for loc, regions in zones.items():
        for region in regions:
            if dbm.intersect(region, model.inv[loc]) != region:
                raise ValueError(f'cover includes valuations outside invariant in {loc}')
            require_covered(loc, dbm.future(region, model.inv[loc]), 'delay')
            for key in model.edges[loc]:
                _, dst, guard, resets = model.by_id[key]
                enabled = dbm.intersect(region, guard)
                if enabled is not None:
                    image = dbm.intersect(dbm.reset(enabled, resets), model.inv[dst])
                    require_covered(dst, image, f'edge {key}')
    return {'status':'verified', 'checked':'inductive cover excluding goal',
            'zones_checked':sum(map(len, zones.values()))}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('model')
    cli.add_argument('goal')
    cli.add_argument('--budget', type=int, default=10000)
    cli.add_argument('--replay', metavar='REPORT')
    cli.add_argument('--certificate', action='store_true', help='include inductive cover for unreachable goals')
    args = cli.parse_args()
    try:
        m = Model(load(args.model))
        if args.replay:
            report = load(args.replay)
            if not isinstance(report, dict):
                raise ValueError('report must be an object')
            if report.get('status') == 'unreachable':
                result = verify_cover(m,report,args.goal)
            else:
                result = check_reachable_report(m,report,args.goal)
        else:
            result = search(m,args.goal,args.budget,args.certificate)
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError) as err:
        cli.exit(2,f'zoneclock: {err}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result['status']=='unknown' else 0


if __name__ == '__main__':
    sys.exit(main())
