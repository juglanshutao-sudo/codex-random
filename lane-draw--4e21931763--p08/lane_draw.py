"""Build, revise and export a local swimming start book."""
import argparse
import hashlib
import io
import csv
import json
import os
import secrets
import tempfile
from pathlib import Path

from ledger import changes_between, lot_changes_between, uid, validate_structure, verify_transition
from seeding import DISTANCES, LANES, RULES, assign, centiseconds, display, draw


def load_csv(raw):
    entries, ids = [], set()
    with io.StringIO(raw.decode('utf-8-sig'), newline='') as f:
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


def decode_json(raw, name):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError(f'duplicate JSON field in {name}')
        return obj
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)


def save(book, path):
    validate_structure(book)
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
    wrapper = decode_json(path.read_bytes(),path.name)
    if not isinstance(wrapper, dict) or set(wrapper) != {'sha256','book'}:
        raise ValueError('not a frozen lane book')
    book = wrapper['book']
    if not isinstance(book,dict) or wrapper.get('sha256') != uid(book):
        raise ValueError('freeze checksum or format invalid; reopen an intact copy')
    validate_structure(book)
    return book


def freeze(args):
    raw = args.csv.read_bytes()
    entries = load_csv(raw)
    inputs = {'entries':receipt(args.csv,raw), 'official_lots':None}
    if args.max_heats is not None and (args.max_heats < 1 or len(entries) > args.max_heats * args.lanes):
        raise ValueError(f'{len(entries)} entries exceed or conflict with the specified heat capacity')
    for text in (args.event, args.session):
        if not text.strip():
            raise ValueError('event and session must contain text')
    official = {}
    if args.lots:
        raw_lots = args.lots.read_bytes()
        official = decode_json(raw_lots,args.lots.name)
        inputs['official_lots'] = {**receipt(args.lots,raw_lots),'reference':args.lot_reference or args.lots.name}
    elif args.lot_reference:
        raise ValueError('--lot-reference requires --lots')
    if not isinstance(official, dict) or any(not isinstance(v,list) or not all(isinstance(s,str) for s in v) for v in official.values()):
        raise ValueError('lots JSON must map time strings to lists of IDs')
    seed = args.seed if args.seed is not None else secrets.token_hex(16)
    lots = draw(entries, seed, official)
    slots = assign(entries,args.lanes,args.distance,lots)
    return {'format':'lane-book/2','inputs':inputs,'reason':'','previous_seed':None,'lot_changes':[],'revision':1,'parent':None,'operation':'freeze','changes':[],
            'event':args.event,'session':args.session,'rules':args.rules,'lanes':args.lanes,
            'distance':args.distance,'max_heats':args.max_heats,'seed':seed,'lots':lots,
            'entries':entries,'withdrawn':[], 'slots':slots,'heats':max(s['heat'] for s in slots.values())}


def revise(book, args):
    member_ids = set(a['id'] for a in book['entries'])
    seed, lots = book['seed'], book['lots']
    if args.action == 'scratch':
        marked = set(args.ids)
        if len(marked) != len(args.ids) or not marked or marked - member_ids or marked & set(book['withdrawn']):
            raise ValueError('provide distinct active IDs to withdraw')
        withdrawn = sorted(set(book['withdrawn']) | marked)
        slots = dict(book['slots'])
        # Positions are reserved until the secretary explicitly requests a new draw.
        heats = book['heats']
    else:
        withdrawn = book['withdrawn']
        reserved = set(withdrawn) & book['slots'].keys()
        if args.action=='redraw':
            if reserved:
                raise ValueError('settle withdrawn positions with reseed before changing the draw seed')
            if not any(v['source']=='seed' for v in lots.values()):
                raise ValueError('there are no tie groups drawn from a seed')
            seed = args.seed
            if seed==book['seed'] or not args.reason.strip():
                raise ValueError('redraw requires a different seed and a reason')
            official = {k:v['ids'] for k,v in lots.items() if v['source']=='official'}
            lots = draw(book['entries'],seed,official)
        elif not reserved:
            raise ValueError('no newly withdrawn positions to reseed')
        active = [a for a in book['entries'] if a['id'] not in withdrawn]
        slots = assign(active, book['lanes'],book['distance'],lots)
        heats = max(s['heat'] for s in slots.values())
    child = {**book,'format':'lane-book/2','inputs':book.get('inputs'),'lot_changes':[],
             'reason':args.reason,'previous_seed':book['seed'] if args.action=='redraw' else None,'seed':seed,'lots':lots,'parent':uid(book),'revision':book['revision']+1,'operation':args.action,
             'withdrawn':withdrawn,'heats':heats,'slots':slots}
    child['changes'] = changes_between(book,child)
    child['lot_changes'] = lot_changes_between(book,child)
    verify_transition(book,child)
    return child


def receipt(path, raw):
    return {'file':path.name,'sha256':hashlib.sha256(raw).hexdigest()}


def verify_sources(book, entries_path, lots_path):
    inputs = book.get('inputs')
    if (entries_path or lots_path) and inputs is None:
        raise ValueError('this legacy lineage has no original byte receipts')
    if entries_path:
        raw = entries_path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=inputs['entries']['sha256'] or load_csv(raw)!=book['entries']:
            raise ValueError('original entry CSV bytes or parsed roster differ')
        print('entry CSV bytes and parsed rows verified')
    if lots_path:
        raw = lots_path.read_bytes()
        source = inputs['official_lots']
        official = {k:v['ids'] for k,v in book['lots'].items() if v['source']=='official'}
        if source is None or hashlib.sha256(raw).hexdigest()!=source['sha256'] or decode_json(raw,lots_path.name)!=official:
            raise ValueError('official lot file bytes or declared draw order differ')
        print(f'official lot bytes and orders verified: {source["reference"]}')


def audit(paths, entries_path=None, lots_path=None):
    previous = None
    for path in paths:
        book = reopen(path)
        if previous is None:
            verify_sources(book,entries_path,lots_path)
            if book['revision'] != 1:
                raise ValueError('audit chain must start with R01')
        else:
            verify_transition(previous,book)
        print(f'R{book["revision"]:02} {book["operation"]} {uid(book)}')
        previous = book
    print(f'{len(paths)} snapshots verified')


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
    build.add_argument('--lot-reference',help='document number or description of the supplied lot record')
    verify = sub.add_parser('audit', help='verify successive freezes from R01 in chronological order')
    verify.add_argument('books',type=Path,nargs='+')
    verify.add_argument('--entries',type=Path,help='compare the original CSV bytes and rows')
    verify.add_argument('--lots',type=Path,help='compare the original official lot bytes and orders')
    for action in ('scratch','reseed','redraw','export'):
        action_parser = sub.add_parser(action)
        action_parser.add_argument('book',type=Path)
        action_parser.add_argument('out',type=Path)
        if action=='scratch':
            action_parser.add_argument('ids',nargs='+')
        if action!='export':
            action_parser.add_argument('--reason',required=action=='redraw',default='')
        if action=='redraw':
            action_parser.add_argument('--seed',required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'audit':
            audit(args.books,args.entries,args.lots)
        elif args.action == 'freeze':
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
