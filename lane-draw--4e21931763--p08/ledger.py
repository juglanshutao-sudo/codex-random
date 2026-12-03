"""Validate a standalone freeze, then verify each transition when ancestors are available."""
import hashlib
import json
import re

from seeding import DISTANCES, LANES, RULES, assign, draw


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def uid(book):
    return hashlib.sha256(canonical(book)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(f'invalid ledger: {message}')


def string(value, blank=False):
    return isinstance(value, str) and (blank or bool(value.strip())) and all(ord(ch) >= 32 for ch in value)


def integer(value, minimum=1):
    return type(value) is int and value >= minimum


def fingerprint(value):
    return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def fields(obj, names, label):
    require(isinstance(obj,dict) and set(obj)==set(names.split()), f'{label} fields')


def positions(slot):
    return (slot['heat'],slot['lane']) if slot else (None,None)


def changes_between(before, after):
    previous, current = set(before['withdrawn']), set(after['withdrawn'])
    changes = []
    for athlete in before['entries']:
        member = athlete['id']
        old = ('withdrawn' if member in previous else 'active', *positions(before['slots'].get(member)))
        new = ('withdrawn' if member in current else 'active', *positions(after['slots'].get(member)))
        if old != new:
            changes.append([member, athlete['name'], *old, *new])
    return changes


def lot_changes_between(before, after):
    changes = []
    for label, lot in after['lots'].items():
        old = before['lots'][label]['ids']
        old_positions = {member:i for i,member in enumerate(old,1)}
        for i, member in enumerate(lot['ids'],1):
            if old_positions[member] != i:
                changes.append([label, member, old_positions[member], i])
    return sorted(changes)


def check_inputs(book):
    sources = book['inputs']
    if sources is None:
        require(book['revision']>1,'initial input receipts missing')
        return
    fields(sources,'entries official_lots','inputs')
    for name in ('entries','official_lots'):
        receipt = sources[name]
        if name=='official_lots' and receipt is None:
            continue
        keys = 'file sha256 reference' if name=='official_lots' else 'file sha256'
        fields(receipt,keys,f'{name} receipt')
        require(string(receipt['file']) and fingerprint(receipt['sha256']),f'{name} receipt')
        if name=='official_lots':
            require(string(receipt['reference']), 'lot document reference')
    require(sources['official_lots'] is not None or not any(lot['source']=='official' for lot in book['lots'].values()),
            'official groups without source receipt')


def check_lot_changes(book):
    changes=book['lot_changes']
    require(isinstance(changes,list) and (book['operation']=='redraw' or not changes),'lot changes')
    seen = set()
    for row in changes:
        require(isinstance(row,list) and len(row)==4, 'lot change columns')
        label, member, old, new = row
        require(string(label) and label in book['lots'] and string(member), 'lot change identity')
        lot = book['lots'][label]
        require(lot['source']=='seed' and integer(old) and integer(new) and old!=new and
                max(old,new)<=len(lot['ids']) and lot['ids'][new-1]==member,'lot change position')
        require((label,member) not in seen,'duplicate lot change')
        seen.add((label,member))
    require(changes==sorted(changes), 'lot change order')
    if book['operation']=='redraw':
        official = {k:v['ids'] for k,v in book['lots'].items() if v['source']=='official'}
        old_draw = draw(book['entries'],book['previous_seed'],official)
        require(any(v['source']=='seed' for v in old_draw.values()), 'redraw has no seeded group')
        require(lot_changes_between({'lots':old_draw},book)==changes, 'recorded lot changes differ from old/new seed replay')


def validate_structure(book):
    require(isinstance(book,dict) and book.get('format') in ('lane-book/1','lane-book/2'), 'format')
    modern = book['format']=='lane-book/2'
    keys='format revision parent operation changes event session rules lanes distance max_heats seed lots entries withdrawn slots heats'
    fields(book, keys+(' inputs reason previous_seed lot_changes' if modern else ''),'book')
    revision, operation = book['revision'], book['operation']
    operations = ('freeze','scratch','reseed','redraw') if modern else ('freeze','scratch','reseed')
    require(integer(revision) and operation in operations, 'revision/operation')
    if modern:
        require(string(book['reason'], blank=(operation!='redraw')), 'revision reason')
        if operation=='redraw':
            require(isinstance(book['previous_seed'],str) and book['previous_seed']!=book['seed'],'previous draw seed')
        else:
            require(book['previous_seed'] is None,'unexpected previous draw seed')
    if revision == 1:
        require(operation == 'freeze' and book['parent'] is None,'initial parent/operation')
    else:
        require(operation != 'freeze' and fingerprint(book['parent']), 'parent/operation')
    require(string(book['event']) and string(book['session']), 'event/session')
    require(book['rules'] in RULES and integer(book['lanes']) and book['lanes'] in LANES, 'rules/lanes')
    require(integer(book['distance']) and book['distance'] in DISTANCES, 'distance')
    require(isinstance(book['seed'],str), 'seed')
    require(isinstance(book['entries'],list) and book['entries'], 'empty roster')
    cap = book['max_heats']
    require(cap is None or (integer(cap) and len(book['entries']) <= cap*book['lanes']), 'heat capacity')
    members = {}
    previous_line = 1
    for i, entry in enumerate(book['entries'],1):
        fields(entry,'id name club cs line',f'entry {i}')
        member = entry['id']
        require(string(member) and member not in members and string(entry['name']) and string(entry['club'],True),f'entry {i} identity')
        require(entry['cs'] is None or (integer(entry['cs']) and entry['cs']<=9999999), f'entry {i} time')
        require(integer(entry['line']) and entry['line']>previous_line, f'entry {i} CSV line')
        previous_line = entry['line']
        members[member] = entry
    require(isinstance(book['lots'],dict), 'lots')
    official = {}
    for label, lot in book['lots'].items():
        fields(lot,'source ids',f'lot {label}')
        require(lot['source'] in ('seed','official') and isinstance(lot['ids'],list)
                and all(string(m) for m in lot['ids']), f'lot {label} source/members')
        if lot['source']=='official':
            official[label] = lot['ids']
    require(draw(book['entries'],book['seed'],official) == book['lots'], 'lot groups/order do not replay')
    scratches = book['withdrawn']
    require(isinstance(scratches,list) and all(string(m) and m in members for m in scratches), 'withdrawn IDs')
    require(scratches == sorted(set(scratches)), 'withdrawn order/duplicates')
    require(isinstance(book['slots'],dict) and book['slots'], 'slots')
    placed = set(book['slots'])
    require((members.keys()-set(scratches)) <= placed <= members.keys(), 'missing active or unknown slot')
    require(operation!='freeze' or not scratches, 'withdrawals on initial freeze')
    require(operation not in ('reseed','redraw') or not (placed & set(scratches)), 'withdrawal placed after reseed')
    for member,slot in book['slots'].items():
        fields(slot,'heat lane rank in_heat',f'{member} slot')
        require(all(integer(n,0) for n in slot.values()), f'{member} slot numbers')
    pool = [a for a in book['entries'] if a['id'] in placed]
    replay = assign(pool,book['lanes'],book['distance'],book['lots'])
    require(replay == book['slots'], 'seed rank, heat or lane differs from replay')
    require(integer(book['heats']) and book['heats']==max(s['heat'] for s in replay.values()),'heat count')
    validate_changes(book,members)
    if modern:
        check_inputs(book)
        check_lot_changes(book)


def validate_changes(book, members):
    changes = book['changes']
    require(isinstance(changes,list), 'changes')
    if book['operation']!='redraw':
        require((not changes) == (book['operation']=='freeze'), 'operation/change count')
    seen = set()
    for row in changes:
        require(isinstance(row,list) and len(row)==8,'change columns')
        member, name, old, old_heat, old_lane, new, new_heat, new_lane = row
        require(string(member) and member in members and member not in seen, 'change ID')
        seen.add(member)
        require(name == members[member]['name'], 'change name')
        require(old in ('active','withdrawn') and new == ('withdrawn' if member in book['withdrawn'] else 'active'), 'change status')
        max_heat = (len(members)+book['lanes']-1)//book['lanes']
        require(integer(old_heat) and old_heat<=max_heat and type(old_lane) is int and old_lane in lane_numbers(book), 'old change position')
        require(all(n is None or integer(n,0) for n in (new_heat,new_lane)) and
                (new_heat,new_lane)==positions(book['slots'].get(member)), 'new change position')
        if book['operation']=='scratch':
            require(old=='active' and new=='withdrawn' and (old_heat,old_lane)==(new_heat,new_lane), 'scratch change')
        else:
            require(old==new and (old_heat,old_lane)!=(new_heat,new_lane), 'reseed change')


def lane_numbers(book):
    start=0 if book['lanes']==10 else 1
    return range(start,start+book['lanes'])


def verify_transition(before, after):
    require(after['parent']==uid(before) and after['revision']==before['revision']+1,'missing/wrong predecessor')
    for key in ('entries','event','session','rules','lanes','distance','max_heats'):
        require(before[key]==after[key], f'inherited {key} changed')
    old, new = set(before['withdrawn']), set(after['withdrawn'])
    require(before.get('inputs')==after.get('inputs'), 'input receipts changed')
    require(not (before['format']=='lane-book/2' and after['format']=='lane-book/1'),'format downgrade')
    if after['operation']=='redraw':
        require(old==new and not (old & before['slots'].keys()), 'redraw requires a settled roster')
        require(before['seed']==after['previous_seed'] and before['seed']!=after['seed'], 'redraw seed history')
        official={k:v['ids'] for k,v in before['lots'].items() if v['source']=='official'}
        require(any(lot['source']=='seed' for lot in before['lots'].values()), 'no seeded tie groups')
        require(draw(before['entries'],after['seed'],official)==after['lots'], 'retained official draw')
        require(lot_changes_between(before,after)==after['lot_changes'], 'lot change list differs from predecessor')
    else:
        require(before['seed']==after['seed'] and before['lots']==after['lots'], 'inherited seed or lots changed')
    if after['operation']=='scratch':
        require(old < new and before['slots']==after['slots'], 'scratch membership or reserved lanes')
    elif after['operation']=='reseed':
        require(old==new and (old & before['slots'].keys()), 'reseed eligibility')
    require(changes_between(before,after)==after['changes'], 'change list differs from predecessor')
