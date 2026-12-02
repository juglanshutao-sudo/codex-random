"""Build, revise and export a local swimming start book."""
import argparse
import csv
import hashlib
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

from seeding import DISTANCES, LANES, RULES, assign, centiseconds, display, draw


def load_csv(path):
    entries, ids = [], set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.DictReader(f, strict=True)
        if rows.fieldnames is None or sorted(rows.fieldnames) != sorted(['id','name','club','time']):
            raise ValueError('CSV header must contain id,name,club,time exactly once')
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f'line {rows.line_num}: incorrect field count')
            row = {k:v.strip() for k,v in row.items()}
            member = row['id']
            if not member or not row['name'] or member in ids:
                raise ValueError(f'line {rows.line_num}: missing name/ID or duplicate ID {member!r}')
            if any(any(ord(char)<32 for char in value) for value in row.values()):
                raise ValueError(f'line {rows.line_num}: control character in field')
            try:
                cs = centiseconds(row['time'])
            except ValueError as exc:
                raise ValueError(f'line {rows.line_num}: {exc}') from exc
            ids.add(member)
            entries.append({'id':member, 'name':row['name'], 'club':row['club'], 'cs':cs, 'line':rows.line_num})
    if not entries:
        raise ValueError('CSV has no entries')
    return entries


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode()


def uid(book):
    return hashlib.sha256(canonical(book)).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(book, path):
    encoded = json.dumps({'sha256':uid(book), 'book':book}, ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
    try:
        tmp.write_text(encoded+'\n', encoding='utf-8')
        os.link(tmp, path)  # immutable destination; concurrent writers cannot replace an existing file
    finally:
        tmp.unlink()
    print(f'R{book["revision"]:02} {uid(book)[:12]}  {path}')


def reopen(path):
    wrapper = read_json(path)
    if not isinstance(wrapper, dict) or 'book' not in wrapper:
        raise ValueError('not a frozen lane book')
    book = wrapper['book']
    if not isinstance(book,dict) or wrapper.get('sha256') != uid(book) or book.get('format') != 'lane-book/1':
        raise ValueError('freeze checksum or format invalid; reopen an intact copy')
    return book


def freeze(args):
    entries = load_csv(args.csv)
    if args.max_heats is not None and (args.max_heats < 1 or len(entries) > args.max_heats * args.lanes):
        raise ValueError(f'{len(entries)} entries exceed or conflict with the specified heat capacity')
    for text in (args.event, args.session):
        if not text.strip():
            raise ValueError('event and session must contain text')
    official = read_json(args.lots) if args.lots else {}
    if not isinstance(official, dict) or any(not isinstance(v,list) or not all(isinstance(s,str) for s in v) for v in official.values()):
        raise ValueError('lots JSON must map time strings to lists of IDs')
    seed = args.seed if args.seed is not None else secrets.token_hex(16)
    lots = draw(entries, seed, official)
    slots = assign(entries,args.lanes,args.distance,lots)
    return {'format':'lane-book/1','revision':1,'parent':None,'operation':'freeze','changes':[],
            'event':args.event,'session':args.session,'rules':args.rules,'lanes':args.lanes,
            'distance':args.distance,'max_heats':args.max_heats,'seed':seed,'lots':lots,
            'entries':entries,'withdrawn':[], 'slots':slots,'heats':max(s['heat'] for s in slots.values())}


def revise(book, args):
    member_ids = set(a['id'] for a in book['entries'])
    if args.action == 'scratch':
        marked = set(args.ids)
        if len(marked) != len(args.ids) or not marked or marked - member_ids or marked & set(book['withdrawn']):
            raise ValueError('provide distinct active IDs to withdraw')
        withdrawn = sorted(set(book['withdrawn']) | marked)
        slots = dict(book['slots'])
        # Positions are reserved until the secretary explicitly requests a new draw.
        heats = book['heats']
    else:
        if args.ids:
            raise ValueError('reseed accepts no athlete IDs; use scratch first')
        withdrawn = book['withdrawn']
        if not (set(withdrawn) & book['slots'].keys()):
            raise ValueError('no newly withdrawn positions to reseed')
        active = [a for a in book['entries'] if a['id'] not in withdrawn]
        slots = assign(active, book['lanes'],book['distance'],book['lots'])
        heats = max(s['heat'] for s in slots.values())
    changes = []
    for a in book['entries']:
        member = a['id']
        old, new = book['slots'].get(member), slots.get(member)
        old_status = 'withdrawn' if member in book['withdrawn'] else 'active'
        new_status = 'withdrawn' if member in withdrawn else 'active'
        pos = lambda s: (s['heat'],s['lane']) if s else (None,None)
        if pos(old) != pos(new) or old_status != new_status:
            changes.append([member,a['name'],old_status,*pos(old),new_status,*pos(new)])
    return {**book,'parent':uid(book),'revision':book['revision']+1,'operation':args.action,
            'changes':changes,'withdrawn':withdrawn,'heats':heats,'slots':slots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    build = sub.add_parser('freeze', help='import one event and create an immutable draw')
    build.add_argument('csv',type=Path)
    build.add_argument('out',type=Path)
    build.add_argument('--event',required=True)
    build.add_argument('--session',required=True)
    build.add_argument('--lanes',type=int,choices=LANES,required=True)
    build.add_argument('--distance',type=int,choices=DISTANCES,required=True)
    build.add_argument('--rules',choices=RULES,default=RULES[-1])
    build.add_argument('--max-heats',type=int)
    build.add_argument('--seed')
    build.add_argument('--lots',type=Path,help='JSON mapping each official tie time to ordered IDs')
    for action in ('scratch','reseed','export'):
        action_parser = sub.add_parser(action)
        action_parser.add_argument('book',type=Path)
        action_parser.add_argument('out',type=Path)
        if action != 'export':
            action_parser.add_argument('ids',nargs='+' if action=='scratch' else '*')
    args = parser.parse_args(argv)
    try:
        if args.action == 'freeze':
            save(freeze(args), args.out)
        else:
            book = reopen(args.book)
            if args.action == 'export':
                from sheets import export
                export(book, uid(book), args.out)
                print(args.out/'index.html')
            else:
                save(revise(book, args), args.out)
    except (ValueError,OSError,csv.Error) as exc:
        parser.exit(2, f'lane-draw: {exc}\n')


if __name__ == '__main__':
    main()
