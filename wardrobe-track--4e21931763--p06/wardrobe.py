"""Wardrobe Track · file-based dressing plots and minimum dresser tracks."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from itertools import combinations
from math import inf
from pathlib import Path

from routes import minimum_tracks, shortest_walks

FIELDS = 'id scene start end cue_in cue_out actor from to look carry duties'.split()


class Problem(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise Problem(message)


def label(x):
    return isinstance(x, str) and bool(x.strip()) and x == x.strip() and not any(ord(c) < 32 for c in x)


def read_json(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            need(k not in d, f'Duplicate JSON key {k!r}')
            d[k] = v
        return d
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        need(reader.fieldnames == FIELDS, f'Expected CSV header: {",".join(FIELDS)}')
        return list(reader)


def seconds(s):
    need(isinstance(s, str) and re.fullmatch(r'[0-9]+:[0-5][0-9]', s), f'Invalid show clock {s!r}; use MM:SS')
    minutes, sec = s.split(':')
    return 60 * int(minutes) + int(sec)


def clock(s):
    return f'{s // 60:02}:{s % 60:02}'


def split(cell, where):
    result = [s.strip() for s in cell.split('|')] if cell else []
    need(all(label(s) for s in result), f'{where}: empty or invalid pipe-delimited value')
    need(len(result) == len(set(result)), f'{where}: duplicate value')
    return result


def configure(spec):
    need(isinstance(spec, dict), 'Venue JSON must be an object')
    expected = {'show', 'revision', 'places', 'links', 'actors', 'pieces'}
    need(set(spec) == expected, f'Venue fields must be {sorted(expected)}')
    need(label(spec['show']) and label(spec['revision']), 'Show and revision must be nonempty text')
    places, actors, pieces = spec['places'], spec['actors'], spec['pieces']
    for title, names in [('places', places), ('actors', actors)]:
        need(isinstance(names, list) and names and all(label(x) for x in names)
             and len(names) == len(set(names)), f'{title}: expected unique nonempty names')
    need(isinstance(pieces, dict) and all(label(x) and '|' not in x for x in pieces), 'Invalid pieces map')
    for item, pos in pieces.items():
        need(isinstance(pos, dict) and len(pos) == 1 and
             (pos.get('rack') in places or pos.get('actor') in actors), f'{item}: unknown starting rack or actor')
    need(isinstance(spec['links'], list), 'links must be an array')
    used = set()
    for link in spec['links']:
        need(isinstance(link, list) and len(link) == 3, 'Walk links use [from,to,seconds]')
        a, b, t = link
        need(a in places and b in places and a != b and type(t) is int and t >= 0, f'Invalid directed link {link}')
        need((a,b) not in used, f'Duplicate walk link {a} → {b}')
        used.add((a,b))
    return shortest_walks(places, spec['links'])


def events(spec, rows, distance):
    need(isinstance(rows, list) and rows, 'Enter at least one costume or transfer call')
    seen = set()
    jobs = []
    for n, row in enumerate(rows, 2):
        need(isinstance(row, dict) and set(row) == set(FIELDS) and all(isinstance(v, str) for v in row.values()),
             f'CSV row {n}: wrong field count')
        row = {k: v.strip() for k, v in row.items()}
        key = row['id']
        need(label(key) and '#' not in key and key not in seen, f'CSV row {n}: invalid or duplicate cue ID {key!r}')
        seen.add(key)
        for col in ['scene','cue_in','cue_out','from','to']:
            need(label(row[col]), f'{key}: missing or invalid {col}')
        begin, end = seconds(row['start']), seconds(row['end'])
        need(end > begin, f'{key}: end must follow start')
        a, b, actor = row['from'], row['to'], row['actor']
        need(a in spec['places'] and b in spec['places'], f'{key}: unknown backstage station')
        look, carry, duties = [split(row[k], key+' '+k) for k in ('look','carry','duties')]
        need(all(g in spec['pieces'] for g in look + carry), f'{key}: unregistered garment')
        if actor:
            need(actor in spec['actors'] and a == b and not carry, f'{key}: change needs a known actor and a single station')
        else:
            need(a != b and carry and not look and duties, f'{key}: transfer requires two stations, pieces and a dresser')
            need(distance[a,b] != inf, f'{key}: transfer has no open route {a} → {b}')
            need(distance[a,b] <= end-begin, f'{key}: transfer {a} → {b} needs {distance[a,b]}s; window is {end-begin}s')
        jobs.append(dict(row, start=begin, end=end, look=look, carry=carry, duties=duties))
    return sorted(jobs, key=lambda j:(j['start'],j['id']))


def continuity(spec, jobs, distance):
    """Reserve each changing piece until release. Finishes precede starts on ties."""
    positions = {g: next(iter(pos.items())) for g,pos in spec['pieces'].items()}
    last = {}
    timeline = sorted((time, phase, j['id'], j) for j in jobs for time,phase in [(j['start'],1),(j['end'],0)])
    for _, phase, key, j in timeline:
        actor, a, b = j['actor'], j['from'], j['to']
        if phase == 0:
            for g in j['off'] + j['carry']:
                positions[g] = ('rack',b)
            for g in j['on']:
                positions[g] = ('actor',actor)
            continue
        if actor and actor in last:
            prev = last[actor]
            gap = j['start'] - prev['end']
            travel = distance[prev['to'],a]
            need(gap >= 0, f'{key}: {actor} still in {prev["id"]}; overlap {-gap}s')
            need(travel != inf, f'{key}: {actor} after {prev["id"]} has no open route {prev["to"]} → {a}')
            need(travel <= gap, f'{key}: {actor} after {prev["id"]} has {gap}s for {prev["to"]} → {a} ({travel}s)')
        worn = sorted(g for g, pos in positions.items() if actor and pos == ('actor', actor))
        on = [g for g in j['look'] if g not in worn]
        off = [g for g in worn if g not in j['look']]
        for g in on + j['carry']:
            kind, where = positions[g]
            need((kind, where) == ('rack',a), f'{key}: {g} needed at rack {a}; found {kind} {where}')
        for g in off + on + j['carry']:
            positions[g] = ('busy', key)
        j['on'], j['off'] = on, off
        if actor:
            last[actor] = j
    return {g:{k:v} for g,(k,v) in positions.items()}


def compile_plan(spec, rows):
    dist, paths = configure(spec)
    jobs = events(spec, rows, dist)
    final = continuity(spec, jobs, dist)
    slots = [dict(j, key=f'{j["id"]}#{i}', duty=duty) for j in jobs for i,duty in enumerate(j['duties'],1)]
    chains, antichain = minimum_tracks(slots, dist)
    tracks = []
    for chain in chains:
        stops = []
        for i in chain:
            s = slots[i]
            if stops:
                prev = slots[chain[len(stops)-1]]
                a,b = prev['to'],s['from']
                travel = dist[a,b]
                leg = dict(path=paths[a,b], walk=travel, slack=s['start']-prev['end']-travel)
            else:
                leg = None
            stops.append(dict(slot=s['key'], call=s['id'], duty=s['duty'], arrival=leg))
        tracks.append(stops)
    for j in jobs:
        if j['carry']:
            j['carry_path'] = paths[j['from'],j['to']]
            j['carry_walk'] = dist[j['from'],j['to']]
    conflicts = []
    for x,y in combinations(antichain,2):
        a,b = slots[x],slots[y]
        gap = b['start'] - a['end']
        t = dist[a['to'],b['from']]
        conflicts.append(dict(first=a['key'], second=b['key'], gap=gap, walk=None if t == inf else t))
    inputs = dict(venue=spec,calls=rows)
    digest = hashlib.sha256(json.dumps(inputs,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(format='wardrobe-track/1', serial=digest, inputs=inputs, calls=jobs, tracks=tracks,
                minimum=len(chains), lower_bound=[slots[i]['key'] for i in antichain], conflicts=conflicts, final=final)


def validate_record(data):
    if isinstance(data, dict) and data.get('format') == 'wardrobe-handoff/1':
        from handoff import issue
        previous = data.get('previous')
        old, _ = validate_record(previous)
        target = data.get('target')
        need(isinstance(target, dict) and set(target) == {'venue','calls'}, 'Revision lacks target inputs')
        candidate = compile_plan(target['venue'],target['calls'])
        rebuilt, current = issue(previous,old,candidate,data.get('priority'))
        need(json.dumps(rebuilt,sort_keys=True) == json.dumps(data,sort_keys=True),
             'Saved revision differs from its recomputed source')
        return current, old
    need(isinstance(data, dict) and data.get('format') == 'wardrobe-track/1', 'Unknown saved plan format')
    source = data.get('inputs')
    need(isinstance(source,dict) and set(source) == {'venue','calls'}, 'Saved plan lacks source records')
    rebuilt = compile_plan(source['venue'],source['calls'])
    # JSON equality distinguishes numeric and boolean types.
    need(json.dumps(rebuilt,sort_keys=True) == json.dumps(data,sort_keys=True),
         'Saved plan differs from its recomputed source; rebuild from CSV and venue')
    return rebuilt, None


def checked(path):
    return validate_record(read_json(path))[0]


def write(path, data, inputs):
    need(path.resolve() not in {x.resolve() for x in inputs}, 'Output would replace an input')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            temp = f.name
            f.write(data)
        os.replace(temp,path)
    finally:
        if temp:
            Path(temp).unlink(missing_ok=True)


def summary(p):
    spec = p['inputs']['venue']
    return f'{spec["show"]} / {spec["revision"]} [{p["serial"][:12]}] · {len(p["calls"])} calls · {p["minimum"]} dressers minimum'


def evidence(p):
    out = ['Incompatible duties: '+', '.join(p['lower_bound'])]
    for c in p['conflicts']:
        if c['gap'] < 0:
            reason = f'overlap {-c["gap"]}s'
        elif c['walk'] is None:
            reason = 'no open route'
        else:
            reason = f'gap {c["gap"]}s, walk {c["walk"]}s'
        out.append(f'  {c["first"]} / {c["second"]}: {reason}')
    return '\n'.join(out)


def changes(a,b):
    out = [summary(a), '→ '+summary(b)]
    for key in a['inputs']['venue']:
        if a['inputs']['venue'][key] != b['inputs']['venue'][key]:
            out.append(f'Changed venue field: {key}')
    for key in sorted({j['id'] for j in a['calls']+b['calls']}):
        one,two = [next((j for j in p['calls'] if j['id']==key),None) for p in [a,b]]
        if one != two:
            out.append(f'{key} · '+('new call' if one is None else 'removed call' if two is None else
                       'changed '+', '.join(k for k in sorted(one.keys()|two.keys()) if one.get(k)!=two.get(k))))
    def assignments(p):
        return {s['slot']:(i,s['arrival']) for i,t in enumerate(p['tracks'],1) for s in t}
    aa,bb = assignments(a),assignments(b)
    for slot in sorted(aa.keys() & bb.keys()):
        if aa[slot] != bb[slot]:
            out.append(f'{slot}: T{aa[slot][0]:02} → T{bb[slot][0]:02}, arrival {aa[slot][1]} → {bb[slot][1]}')
    return '\n'.join(out)


def main():
    from sheets import render
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    plan = sub.add_parser('plan',help='load venue/CSV, check continuity and save tracks')
    for key in ('venue','calls','out'):
        plan.add_argument(key,type=Path)
    plan.add_argument('--crew',type=int,help='reject if the available staff cannot cover all calls')
    reopen = sub.add_parser('reopen',help='verify a saved plan and optionally print one sheet per track')
    reopen.add_argument('file',type=Path)
    reopen.add_argument('--html',type=Path)
    reopen.add_argument('--full',action='store_true',help='export the full roster instead of a revision notice')
    revise = sub.add_parser('revise',help='reassign a new plan relative to already-issued dresser numbers')
    for key in ('old','new','out'):
        revise.add_argument(key,type=Path)
    revise.add_argument('--priority',choices=['retain','walk'],default='retain')
    diff = sub.add_parser('diff',help='compare two verified revisions')
    diff.add_argument('old',type=Path)
    diff.add_argument('new',type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'revise':
            from handoff import issue
            previous = read_json(args.old)
            old, _ = validate_record(previous)
            target = read_json(args.new)
            need(isinstance(target,dict) and target.get('format')=='wardrobe-track/1',
                 'Target must be a new minimum-staff plan')
            candidate, _ = validate_record(target)
            receipt, p = issue(previous,old,candidate,args.priority)
            write(args.out,json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',[args.old,args.new])
            print(summary(p))
            print(f'Priority {args.priority} · {receipt["moved"]} existing duties reassigned · {receipt["walk"]}s between calls')
            return 0
        if args.command == 'diff':
            old, old_baseline = validate_record(read_json(args.old))
            new, new_baseline = validate_record(read_json(args.new))
            if old_baseline is None and new_baseline is None:
                print(changes(old,new))
            else:
                from handoff import deltas
                print(summary(old), '→ '+summary(new), sep='\n')
                for crew, action, before, after in deltas(old,new):
                    rec = before if action == 'Release' else after
                    owners = ' → '.join(f'D{r["crew"]:02}' if r else 'none' for r in (before,after))
                    print(f'D{crew:02} {action} · {rec["call"]["id"]} · {rec["duty"]} · {owners}')
            return 0
        if args.command == 'plan':
            p = compile_plan(read_json(args.venue),csv_rows(args.calls))
            if args.crew is not None:
                need(args.crew >= 0, 'Available crew must be nonnegative')
                if args.crew < p['minimum']:
                    print(f'{summary(p)}\nShort by {p["minimum"]-args.crew}.\n{evidence(p)}',file=sys.stderr)
                    return 3
            write(args.out,json.dumps(p,ensure_ascii=False,indent=2)+'\n',[args.venue,args.calls])
        else:
            saved = read_json(args.file)
            p, previous = validate_record(saved)
            if args.html:
                from handoff import render_changes
                content = render_changes(previous,p,saved) if previous is not None and not args.full else render(p)
                write(args.html,content,[args.file])
        print(summary(p))
        print(evidence(p))
        return 0
    except (Problem, OSError, ValueError, csv.Error) as e:
        print(f'Cannot issue tracks: {e}',file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
