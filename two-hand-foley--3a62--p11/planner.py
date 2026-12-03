"""Finite 250 ms grid search for a single tabletop performer's two hands."""
import math

TICK = 250
VOICES = ('rice', 'knock', 'comb', 'paper', 'bell', 'cloth')


class ScoreError(ValueError):
    pass


class SearchLimit(Exception):
    pass


def validate(s):
    def demand(ok, msg):
        if not ok:
            raise ScoreError(msg)

    def number(n, lo, hi, grid=1):
        return type(n) is int and lo <= n <= hi and n % grid == 0

    def strings(d, *keys):
        return isinstance(d, dict) and all(isinstance(d.get(k), str) and d[k].strip() for k in keys)

    demand(strings(s, 'title', 'subtitle', 'story'), 'expected a score with title, subtitle and story')
    end = s.get('length')
    demand(number(end, TICK, 180000, TICK), 'length must be 250..180000 ms on the 250 ms grid')
    props = s.get('props')
    demand(isinstance(props, dict) and 1 <= len(props) <= 6, 'bench holds 1 to 6 props')
    locations, stations = set(), set()
    for key, p in props.items():
        demand(strings(p, 'name', 'short', 'station', 'note'), f'{key}: missing prop labels')
        demand(number(p.get('x'), 0, 2) and number(p.get('y'), 0, 1), f'{key}: bench x=0..2, y=0..1')
        xy = (p['x'], p['y'])
        demand(xy not in locations and p['station'] not in stations, f'{key}: duplicate bench station')
        locations.add(xy)
        stations.add(p['station'])
        demand(p.get('preferred') in ('L','R') and p.get('voice') in VOICES, f'{key}: invalid preferred hand or voice')
        for field in ('setup','release'):
            demand(number(p.get(field), 0, end, TICK), f'{key}: {field} off grid or outside scene')
    cues = s.get('cues')
    demand(isinstance(cues, list) and 1 <= len(cues) <= 64, 'expected 1..64 cues')
    ids = set()
    for c in cues:
        demand(strings(c, 'id','prop','name','action','hand'), 'missing cue id, prop, name, action or hand')
        key = c['id']
        demand(key not in ids, f'{key}: duplicate cue ID')
        ids.add(key)
        demand(c['prop'] in props, f'{key}: unknown prop {c["prop"]}')
        demand(c['hand'] in ('L','R','either','both'), f'{key}: unknown hand')
        window = c.get('window')
        demand(isinstance(window, list) and len(window)==2 and all(number(v, 0, end, TICK) for v in window), f'{key}: invalid window')
        demand(number(c.get('target'), window[0], window[1], TICK), f'{key}: target outside window or grid')
        demand(number(c.get('duration'), TICK, end, TICK), f'{key}: invalid duration')
        strokes = c.get('strokes')
        demand(isinstance(strokes,list) and 1 <= len(strokes) <= 64 and all(number(v,0,c['duration']-1) for v in strokes), f'{key}: strokes outside gesture')
        demand(strokes[0]==0 and strokes==sorted(set(strokes)), f'{key}: strokes must begin at 0 and increase')
        demand(type(c.get('gain')) in (float,int) and math.isfinite(c['gain']) and 0<c['gain']<=1, f'{key}: gain must be (0,1]')
    secs = s.get('sections')
    demand(isinstance(secs,list) and len(secs)>0 and all(strings(v,'name','direction') and number(v.get('start'),0,end-1,TICK) for v in secs), 'invalid scene sections')
    starts=[v['start'] for v in secs]
    demand(starts[0]==0 and starts==sorted(set(starts)), 'sections must increase from 0')


def domains(score):
    options={}
    for c in score['cues']:
        p=score['props'][c['prop']]
        hands={'either':[p['preferred'], 'R' if p['preferred']=='L' else 'L'], 'both':['LR'],'L':['L'],'R':['R']}[c['hand']]
        low,high=c['window']
        times=sorted(range(low,high+1,TICK),key=lambda t:(abs(t-c['target']),t))
        options[c['id']] = [
            dict(id=c['id'], prop=c['prop'], hand=h, take=t-p['setup'], hit=t, stop=t+c['duration'], free=t+c['duration']+p['release'])
            for t in times if t-p['setup']>=0 and t+c['duration']+p['release']<=score['length'] for h in hands]
    return options


def distance(props, a, b):
    first, second = props[a['prop']], props[b['prop']]
    return abs(first['x']-second['x']) + abs(first['y']-second['y'])


def conflict(a, b, props, travel):
    """Distance between any two same-hand cues is a necessary bound by triangle inequality."""
    shared = ''.join(h for h in a['hand'] if h in b['hand'])
    first, second = sorted((a, b), key=lambda c: (c['take'], c['id']))
    gap = second['take'] - first['free']
    if gap < 0 and (shared or a['prop'] == b['prop']):
        return 'occupied'
    if shared and gap < distance(props, a, b) * travel:
        return 'travel'
    return None


def rehearsal(score, schedule, travel):
    props = score['props']
    transitions = []
    for hand in ('L', 'R'):
        part = sorted((r for r in schedule if hand in r['hand']), key=lambda r:r['take'])
        for previous, current in zip(part, part[1:]):
            steps = distance(props, previous, current)
            gap = current['take'] - previous['free']
            transitions.append(dict(hand=hand, previous=previous['id'], cue=current['id'],
                origin=props[previous['prop']]['station'], destination=props[current['prop']]['station'],
                freed=previous['free'], take=current['take'], hit=current['hit'], cells=steps,
                setup=current['hit']-current['take'], gap=gap, required=steps*travel, spare=gap-steps*travel))
    choices = domains(score)
    windows = {}
    for c in score['cues']:
        if c['window'][0] == c['window'][1]:
            continue
        others = [r for r in schedule if r['id'] != c['id']]
        accepted = {r['hit'] for r in choices[c['id']]
                    if all(not conflict(r, other, props, travel) for other in others)}
        windows[c['id']] = dict(window=c['window'], target=c['target'], playable=sorted(accepted))
    return dict(reach_ms_per_cell=travel, transitions=transitions, fixed_neighbour_windows=windows)


def search(remaining, budget, props, travel):
    if not remaining:
        return []
    if budget[0] == 0:
        raise SearchLimit
    budget[0]-=1
    key=min(remaining,key=lambda k:(len(remaining[k]),k))
    for plan in remaining[key]:
        reduced={k:[b for b in opts if not conflict(plan,b,props,travel)] for k,opts in remaining.items() if k!=key}
        if all(reduced.values()):
            suffix=search(reduced,budget,props,travel)
            if suffix is not None:
                return [plan]+suffix
    return None


def solve(score,budget=100000,travel=None):
    validate(score)
    if travel is None:
        travel = score.get("reach_ms_per_cell", 0)
    if type(travel) is not int or not 0 <= travel <= 4000 or travel % TICK:
        raise ScoreError('travel must be 0..4000 ms per bench cell, on the 250 ms grid')
    props=score['props']
    opts=domains(score)
    visits=[budget]
    try:
        schedule=search(opts,visits,props,travel)
    except SearchLimit:
        return dict(status='unknown', reason='search budget exhausted', budget=budget)
    if schedule is not None:
        return dict(status='feasible', tick_ms=TICK, schedule=sorted(schedule,key=lambda r:(r['hit'],r['id'])), visited=budget-visits[0], rehearsal=rehearsal(score,schedule,travel))
    # Remove irrelevant cues while retaining an independently replayable failing subsystem.
    core=dict(opts)
    minimal=True
    for key in opts:
        trial={k:v for k,v in core.items() if k!=key}
        try:
            if search(trial,visits,props,travel) is None:
                core=trial
        except SearchLimit:
            minimal=False
            break
    witness=dict(cues=list(core), deletion_minimal=minimal, candidates=core,
                 rule='All choices for this core are incompatible as a set. Each hand and prop is exclusive on [take,free). Shared hands require bench distance times reach_ms_per_cell between cues.')
    for tick in range(0, score['length'], TICK):
        mandatory=[k for k,v in core.items() if v and all(c['take']<=tick<c['free'] for c in v)]
        required=sum(min(len(c['hand']) for c in core[k]) for k in mandatory)
        if required>2:
            witness.update(interval=[tick,tick+TICK], required_hands=required, available_hands=2, mandatory=mandatory)
            break
    witness['reach_ms_per_cell'] = travel
    if len(core) == 2:
        first, second = core.values()
        if first and second:
            counts = {'occupied': 0, 'travel': 0}
            best = None
            for a in first:
                for b in second:
                    reason = conflict(a, b, props, travel)
                    counts[reason] += 1
                    if reason == 'travel':
                        earlier, later = sorted((a,b), key=lambda r:r['take'])
                        gap = later['take'] - earlier['free']
                        cells = distance(props,a,b)
                        shortage = cells * travel - gap
                        if best is None or shortage < best['short_by']:
                            best = dict(previous=earlier['id'], cue=later['id'], freed=earlier['free'],
                                        take=later['take'], cells=cells, gap=gap, required=cells*travel, short_by=shortage)
            witness['pair_failures'] = counts
            if best:
                witness['closest_travel_pair'] = best
    return dict(status='infeasible', tick_ms=TICK, certificate=witness)
