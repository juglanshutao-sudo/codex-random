"""Same-show revisions for numbered dressers. Minimize changes or walking at minimum headcount."""
import hashlib
import json
from html import escape
from sheets import CSS

POLICIES = ('retain', 'walk')
STATE_LIMIT = 30000


def duty_index(plan):
    """Use the written duty and cue ID so that reordering simultaneous duties preserves identity."""
    calls = {c['id']: c for c in plan['calls']}
    indexed = {}
    for crew, track in enumerate(plan['tracks'], 1):
        prev = None
        for stop in track:
            call = calls[stop['call']]
            indexed[(stop['call'], stop['duty'])] = dict(
                crew=crew, duty=stop['duty'], call=call, previous=prev, arrival=stop['arrival'])
            prev = stop['call']
    return indexed


def schedule(old, target, policy):
    from wardrobe import configure, need
    need(policy in POLICIES, 'Unknown revision priority')
    venue = target['inputs']['venue']
    need(venue['show'] == old['inputs']['venue']['show'], 'A revision must have the same show title')
    distance, paths = configure(venue)
    known = duty_index(old)
    slots = [(j, duty, i) for j in target['calls'] for i, duty in enumerate(j['duties'],1)]
    required = target['minimum']
    staff = max(required, len(old['tracks']))
    # State retains the most recent call for each named dresser. At the same state
    # every future feasible continuation and incremental cost is identical.
    frontier = {(-1,) * staff: (0, 0, ())}
    for i, (job, duty, _) in enumerate(slots):
        old_owner = known.get((job['id'], duty), {}).get('crew')
        next_frontier = {}
        for tails, (first, second, picks) in frontier.items():
            can_open = sum(t != -1 for t in tails) < required
            for d, tail in enumerate(tails):
                walk = 0
                if tail == -1:
                    if not can_open:
                        continue
                else:
                    before = slots[tail][0]
                    walk = distance[before['to'], job['from']]
                    if before['end'] + walk > job['start']:
                        continue
                moved = int(old_owner is not None and old_owner != d + 1)
                cost = (moved, walk) if policy == 'retain' else (walk, moved)
                state = tails[:d] + (i,) + tails[d+1:]
                candidate = (first + cost[0], second + cost[1], picks + (d,))
                if state not in next_frontier or candidate < next_frontier[state]:
                    next_frontier[state] = candidate
                    need(len(next_frontier) <= STATE_LIMIT,
                         f'Revision exceeded {STATE_LIMIT} live states at {job["id"]}; ordinary minimum-staff plan is available')
        frontier = next_frontier
    first, second, picks = min(frontier.values())
    tracks = [[] for _ in range(staff)]
    tails = [None] * staff
    for d, (job, duty, n) in zip(picks, slots):
        prev = tails[d]
        leg = None
        if prev is not None:
            a, b = prev['to'], job['from']
            walk = distance[a,b]
            leg = dict(path=paths[a,b], walk=walk, slack=job['start']-prev['end']-walk)
        tracks[d].append(dict(slot=f'{job["id"]}#{n}', call=job['id'], duty=duty, arrival=leg))
        tails[d] = job
    while tracks and not tracks[-1]:
        tracks.pop()
    moved, walk = (first, second) if policy == 'retain' else (second, first)
    return tracks, moved, walk


def issue(previous_record, old, target, policy):
    tracks, moved, walk = schedule(old, target, policy)
    fingerprint = json.dumps([old['serial'], target['serial'], policy, tracks], ensure_ascii=False,
                             sort_keys=True, separators=(',',':')).encode()
    serial = hashlib.sha256(fingerprint).hexdigest()
    receipt = dict(format='wardrobe-handoff/1', serial=serial, previous=previous_record,
                   target=target['inputs'], priority=policy, minimum=target['minimum'],
                   moved=moved, walk=walk, tracks=tracks)
    return receipt, dict(target, tracks=tracks, serial=serial)


def work(rec):
    """Only fields a dresser reads. A colleague's reordered duties do not change this card."""
    c = rec['call']
    return tuple(c.get(k) for k in ('start','end','actor','scene','from','to','cue_in','cue_out',
                                    'on','off','carry','carry_path','carry_walk'))


def deltas(old, new):
    before, after = duty_index(old), duty_index(new)
    cards = []
    for k in sorted(before.keys() | after.keys()):
        a, b = before.get(k), after.get(k)
        if a and (not b or a['crew'] != b['crew']):
            cards.append((a['crew'], 'Release', a, b))
        if b and (not a or a['crew'] != b['crew']):
            cards.append((b['crew'], 'Take', a, b))
        if a and b and a['crew'] == b['crew']:
            if work(a) != work(b) or a['previous'] != b['previous'] or a['arrival'] != b['arrival']:
                cards.append((b['crew'], 'Update', a, b))
    def order(card):
        crew, action, a, b = card
        active = a if action == 'Release' else b
        return crew, active['call']['start'], active['call']['id'], action, active['duty']
    return sorted(cards,key=order)


HANDOFF_CSS = """
h1{font-size:2.35em}.revision{margin:2px 0 12px;overflow-wrap:anywhere}
.status{font:bold .8em/1.4 Arial,sans-serif;text-transform:uppercase;letter-spacing:.05em}
.before{color:#49534d}.change{border-left:3px solid #214d40;padding-left:10px;margin-top:5px}
article{grid-template-columns:7.2em minmax(0,1fr)}article h2{font-size:1.08em}
.arrival{font-size:.91em}.meta{font-size:.84em}
@media print{.arrival{font-size:10pt}section footer{break-before:avoid}}
@media screen and (max-width:520px){article{grid-template-columns:5.45em minmax(0,1fr)}}
"""


def location(c):
    return c['from'] if c['from']==c['to'] else c['from']+' → '+c['to']


def describe(rec):
    from wardrobe import clock
    c = rec['call']
    e = escape
    if rec['arrival'] is None:
        leg = 'Preset at ' + c['from']
    else:
        r = rec['arrival']
        leg = (f'After {rec["previous"]} · ' + ' → '.join(r['path']) +
               f' · walk {r["walk"]}s · {r["slack"]}s spare')
    text = (f'{clock(c["start"])}–{clock(c["end"])} · {location(c)} · {c["actor"] or "Rack transfer"}'
            f' · {c["scene"]}')
    parts = [f'<p>{e(text)}</p>', f'<p>{e(c["cue_in"])} → {e(c["cue_out"])}</p>']
    for field in ('off','on','carry'):
        if c[field]:
            parts.append(f'<p>{field.capitalize()} · {e(" / ".join(c[field]))}</p>')
    if c['carry']:
        parts.append(f'<p>Carry via {e(" → ".join(c["carry_path"]))} · {c["carry_walk"]}s walk</p>')
    tight = ' tight' if rec['arrival'] and rec['arrival']['slack']==0 else ''
    parts.append(f'<p class="arrival{tight}">{e(leg)}</p>')
    return ''.join(parts)


def render_changes(old, new, receipt):
    from wardrobe import clock
    cards = deltas(old,new)
    title = escape(new['inputs']['venue']['show'])
    before = escape(old['inputs']['venue']['revision'])+' · '+old['serial'][:12]
    after = escape(new['inputs']['venue']['revision'])+' · '+new['serial'][:12]
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>{title} · Dresser amendments</title><style>{CSS}{HANDOFF_CSS}</style><main>']
    for crew in sorted({c[0] for c in cards} or {0}):
        heading = f'Dresser {crew:02} amendments' if crew else 'No dresser changes'
        parts.append(f'<section><header><div class="meta"><strong>{title}</strong><span>WARDROBE / CHANGE NOTICE</span></div>'
                     f'<h1>{heading}</h1><p class="revision">Replaces {before}<br>Issue {after}</p></header>')
        if not cards:
            parts.append('<p>All duties and arrivals carry forward.</p>')
        for _, action, a, b in (c for c in cards if c[0] == crew):
            rec = a if action == 'Release' else b
            call = rec['call']
            if action == 'Release':
                tag = f'To dresser {b["crew"]:02}' if b else 'Withdrawn duty'
            elif action == 'Take':
                tag = f'From dresser {a["crew"]:02}' if a else 'Added duty'
            else:
                tag = 'Same dresser'
            parts.append(f'<article><aside><time>{clock(call["start"])}</time><span>{escape(call["id"])}</span></aside><div>'
                         f'<div class="status">{action} · {tag}</div>'
                         f'<h2>{escape(rec["duty"])}</h2>')
            if action == 'Update':
                if work(a) == work(b):
                    prev = a['arrival']
                    old_leg = ('Preset at '+a['call']['from'] if prev is None else
                               f'After {a["previous"]} · ' + ' → '.join(prev['path']) +
                               f' · walk {prev["walk"]}s · {prev["slack"]}s spare')
                    parts.append(f'<p class="before">Was · {escape(old_leg)}</p>')
                else:
                    parts.append('<div class="before"><strong>Previous call</strong>'+describe(a)+'</div>')
            instruction = 'Withdraw these instructions' if action == 'Release' else 'Use these instructions'
            parts.append('<div class="change"><strong>'+instruction+'</strong>'+describe(rec)+'</div></div></article>')
        parts.append(f'<footer>{heading} · {after}</footer></section>')
    return ''.join(parts)+'</main></html>\n'
