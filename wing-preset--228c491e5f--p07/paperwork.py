"""Build crew sheets and compare two independently replayed revisions."""
from html import escape
from ledger import PlanError, replay


def place_text(plan, key):
    p = plan['places'][key]
    return f"{p['name']} [{key}]"


def cue_text(plan, move):
    cue = plan['cues'][move['cue']]
    return f"{cue['scene']} · {cue['id']} / {move['step']} · {cue['name']}"


def anchor(plan, move_id):
    if not move_id:
        return 'preset'
    move = plan['moves'][move_id]
    return f"{move['cue']} / {move['step']} ({move_id})"


def sheets(plan, run):
    pages = {'wing/left': {'title':'Stage left', 'rows':{}},
             'wing/right': {'title':'Stage right', 'rows':{}},
             'reset': {'title':'Curtain reset', 'rows':{}}}
    for p in sorted(plan['places']):
        if plan['places'][p]['kind'] == 'person':
            pages['person/'+p] = {'title':place_text(plan,p), 'rows':{}}
    for p in sorted(plan['props']):
        pages['copy/'+p] = {'title':f"{plan['props'][p]['name']} [{p}]", 'rows':{}}

    def dispatch(row, places, curtain=False):
        targets = {'copy/'+row['copy']}
        if curtain:
            targets.add('reset')
        for key in places:
            p = plan['places'][key]
            if p['kind'] == 'person':
                targets.add('person/'+key)
            if p['wing'] != 'none':
                targets.add('wing/'+p['wing'])
        for target in sorted(targets):
            pages[target]['rows'][row['key']] = row

    for key, p in sorted(plan['props'].items()):
        person, start = p['preset_by'], p['preset']
        dispatch(dict(key='preset/'+key,when='Before house opens',copy=key,name=p['name'],
                      action='Set at '+place_text(plan,start),crew=place_text(plan,person),
                      status='preset',note='Verify physical copy and mark.'), [start,person])
    for key, entry in run['trace'].items():
        m, status, before = entry['move'], entry['status'], entry['before']
        prop = m['prop']
        relevant = [m['from'],m['to'],m['operator']]
        note = ''
        if status != 'ok':
            relevant.append(before['position'])
            note = (f"Expected {place_text(plan,m['from'])}. Replay position {place_text(plan,before['position'])}. "
                    f"Last confirmed action {anchor(plan,before['last'])}.")
            if status == 'collision':
                note += ' Multiple moves for this copy share a cue and step.'
            if before['conflict']:
                note += ' Open break at '+anchor(plan,before['conflict'])+'.'
        dispatch(dict(key='move/'+key,when=cue_text(plan,m),copy=prop,name=plan['props'][prop]['name'],
                      action=f"{place_text(plan,m['from'])} → {place_text(plan,m['to'])}",
                      crew=place_text(plan,m['operator']),status=status,note=note), relevant)
    for key, p in sorted(plan['props'].items()):
        state = run['final'][key]
        source, dest, person = state['position'], p['home'], p['reset_by']
        held = state['conflict'] is not None
        if held:
            note = ('Locate copy before returning. Last confirmed action '+anchor(plan,state['last'])+
                    '. Open break at '+anchor(plan,state['conflict'])+'.')
            action = f"Check {place_text(plan,source)} first. Return to {place_text(plan,dest)}."
        elif source == dest:
            note, action = 'Check in place.', 'Verify at '+place_text(plan,dest)
        else:
            note, action = 'Return and sign.', f"{place_text(plan,source)} → {place_text(plan,dest)}"
        dispatch(dict(key='reset/'+key,when='After curtain',copy=key,name=p['name'],action=action,
                      crew=place_text(plan,person),status='hold' if held else 'reset',note=note),
                 [source,dest,person],curtain=True)
    return pages


def change_kind(old, new):
    if old is None:
        return 'added'
    if new is None:
        return 'removed'
    return 'edited' if old != new else 'same'


def compare(old, new):
    if old['production'] != new['production']:
        raise PlanError("production IDs differ; compare revisions of the same show")
    before, after = replay(old), replay(new)
    events = []
    for mid in dict.fromkeys([*after['trace'],*before['trace']]):
        a, b = before['trace'].get(mid), after['trace'].get(mid)
        def definition(plan, entry):
            if entry:
                m = entry['move']
                return (m, plan['cues'][m['cue']])
        direct = change_kind(definition(old,a), definition(new,b))
        left, right = (a and a['status']), (b and b['status'])
        if not a or not b:
            impact = direct
        elif left == 'ok' and right != 'ok':
            impact = 'new conflict'
        elif left != 'ok' and right == 'ok':
            impact = 'restored'
        elif right != 'ok':
            impact = 'open conflict'
        elif a['before']['position'] != b['before']['position'] and a['after']['position'] == b['after']['position']:
            impact = 'rejoined'
        elif a['after']['position'] != b['after']['position']:
            impact = 'different custody'
        else:
            impact = 'still valid'
        events.append(dict(move=mid, direct=direct, impact=impact, old=left, new=right,
                           previous=a, current=b))
    prior_pages, next_pages = sheets(old,before), sheets(new,after)
    page_changes = {}
    for pid in sorted(prior_pages.keys() | next_pages.keys()):
        a = prior_pages.get(pid,{'title':'','rows':{}})
        b = next_pages.get(pid,{'title':'','rows':{}})
        rows = []
        for key in dict.fromkeys([*b['rows'], *a['rows']]):
            left, right = a['rows'].get(key), b['rows'].get(key)
            kind = change_kind(left,right)
            if kind != 'same':
                rows.append(dict(key=key, change=kind, old=left,new=right))
        common = a['rows'].keys() & b['rows'].keys()
        order_a = [k for k in a['rows'] if k in common]
        order_b = [k for k in b['rows'] if k in common]
        if rows or a['title'] != b['title'] or order_a != order_b:
            page_changes[pid] = dict(title=b['title'] or a['title'], changes=rows,
                                     reordered=order_a!=order_b, prior_order=order_a, current_order=order_b, holds=sorted({r['copy'] for r in b['rows'].values()
                                         if r['status'] not in ('ok','preset','reset')}))
    return dict(production=old['production'], old_revision=old['revision'], new_revision=new['revision'],
                events=events,pages=page_changes, holds=sorted(k for k,state in after['final'].items() if state['conflict']))


def select_notice(diff, keys):
    """Select affected role sheets and the changed actions assigned to those sheets."""
    pages = {}
    for key in keys:
        if key not in diff['pages']:
            raise PlanError(f"no changed sheet {key!r}; affected: {', '.join(diff['pages'])}")
        pages[key] = diff['pages'][key]
    moves = {change['key'][5:] for page in pages.values() for change in page['changes']
             if change['key'].startswith('move/')}
    for page in pages.values():
        for old, new in zip(page['prior_order'], page['current_order']):
            if old != new:
                moves.update(key[5:] for key in (old, new) if key.startswith('move/'))
    return dict(diff, pages=pages, holds=sorted({copy for p in pages.values() for copy in p['holds']}),
                events=[event for event in diff['events'] if event['move'] in moves])


def esc(value):
    return escape(str(value),quote=True)


CSS = """
*{box-sizing:border-box}body{margin:0 auto;max-width:1050px;padding:1.4rem;
font:16px/1.45 system-ui,sans-serif;color:#14181b;background:white}
h1,h2{line-height:1.16}h2{margin-top:.35rem}header,p{margin:.5rem 0}
.sheet{margin:2rem 0;padding:1rem 0;border-top:4px solid}
table{border-collapse:collapse;width:100%;margin:1rem 0;overflow-wrap:anywhere}
th,td{text-align:left;vertical-align:top;padding:.5rem;border-bottom:1px solid #aaa}
thead{display:table-header-group}small{display:block}.problem{font-weight:bold;color:#80250c}
nav a{display:inline-block;padding:.22rem .5rem}tr{break-inside:avoid}
@media print{@page{margin:12mm}body{padding:0;font-size:10pt;max-width:none}
nav{display:none}.sheet{break-before:page;margin:0}.sheet:first-of-type{break-before:auto}
th,td{padding:4pt}.problem{color:black}}
"""


def cellrow(row):
    problem = row['status'] not in ('preset','ok','reset')
    return (f"<tr><td>{esc(row['when'])}</td><td><strong>{esc(row['copy'])}</strong>"
            f"<small>{esc(row['name'])}</small></td><td>{esc(row['action'])}</td><td>{esc(row['crew'])}</td>"
            f"<td class={'problem' if problem else 'normal'}>{'HOLD' if problem else '□'} {esc(row['status'])}"
            f"<small>{esc(row['note'])}</small></td></tr>")


def document(title, body):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title><style>'+CSS+
            '</style><main>'+body+'</main></html>')


def render_packet(plan, pages):
    title = f"{plan['title']} · {plan['revision']}"
    sections = []
    nav = []
    for i, (key, p) in enumerate(pages.items(),1):
        nav.append(f'<a href="#s{i}">{esc(p["title"])}</a>')
        rows = ''.join(cellrow(r) for r in p['rows'].values())
        sections.append(f'<section class="sheet" id="s{i}"><header>{esc(title)} · {esc(key)}</header>'
                        f"<h2>{esc(p['title'])}</h2><p>Performance __________ &nbsp; Initials __________</p>"
                        '<table><thead><tr><th>Call</th><th>Copy</th><th>Instruction</th><th>Assigned</th><th>Check</th>'
                        '</tr></thead><tbody>'+rows+'</tbody></table>'+
                        ('' if rows else '<p>No assigned actions.</p>')+'</section>')
    return document(title,'<h1>Prop crew packet</h1><nav>'+''.join(nav)+'</nav>'+''.join(sections))


def row_text(r):
    if not r:
        return '—'
    return ' · '.join(x for x in (r['when'], r['copy'], r['name'], r['action'],r['crew'],r['status'],r['note']) if x)


def hold_notice(copies):
    if not copies:
        return ''
    return '<p class="problem"><strong>HOLD · </strong>Verify custody before using the marked copies: ' + esc(', '.join(copies)) + '.</p>'


def render_diff(old, new, diff):
    title = f"{new['title']} · {old['revision']} → {new['revision']}"
    parts = [f'<section class="sheet"><header>{esc(title)}</header><h1>Revision call</h1>' + hold_notice(diff['holds']),
             '<table><thead><tr><th>Action</th><th>Script edit</th><th>Consequence</th><th>Previous call</th>'
             '<th>Current call</th></tr></thead><tbody>']
    def event_cell(plan,entry):
        if not entry:
            return '—'
        m = entry['move']
        return esc(f"{cue_text(plan,m)} · {m['prop']} · {place_text(plan,m['from'])} → "
                   f"{place_text(plan,m['to'])} · {place_text(plan,m['operator'])} · {entry['status']}")
    for e in diff['events']:
        parts.append(f"<tr><td>{esc(e['move'])}</td><td>{esc(e['direct'])}</td><td>{esc(e['impact'])}</td>"
                     f"<td>{event_cell(old,e['previous'])}</td><td>{event_cell(new,e['current'])}</td></tr>")
    parts.append('</tbody></table><p>Changed sheets: '+esc(', '.join(diff['pages']) or 'none')+'</p></section>')
    for key,p in diff['pages'].items():
        parts.append(f'<section class="sheet"><header>{esc(title)} · {esc(key)}</header><h2>{esc(p["title"])}</h2>')
        parts.append(hold_notice(p['holds']))
        if p['reordered']:
            parts.append('<p>Running order changed.</p><table><thead><tr><th>Position</th>'
                         '<th>Previous sequence</th><th>Current sequence</th></tr></thead><tbody>')
            for position, (a,b) in enumerate(zip(p['prior_order'], p['current_order']),1):
                if a != b:
                    parts.append(f'<tr><td>{position}</td><td>{esc(a)}</td><td>{esc(b)}</td></tr>')
            parts.append('</tbody></table>')
        parts.append('<table><thead><tr><th>Edit</th><th>Previous instruction</th><th>Current instruction</th></tr></thead><tbody>')
        for item in p['changes']:
            parts.append(f"<tr><td>{esc(item['change'])}</td><td>{esc(row_text(item['old']))}</td>"
                         f"<td>{esc(row_text(item['new']))}</td></tr>")
        parts.append('</tbody></table></section>')
    return document(title,''.join(parts))
