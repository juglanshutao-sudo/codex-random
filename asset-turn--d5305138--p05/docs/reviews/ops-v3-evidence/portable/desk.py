#!/usr/bin/env python3
"""Asset Turn • local equipment counter"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from counter import Counter, need
from journal import Journal

FORMAT = "asset-turn/1"


def parser():
    cli = argparse.ArgumentParser(description="Asset Turn | shared equipment, custody and booking journal")
    cli.add_argument("--db", default="counter.sqlite", help="SQLite counter file")
    cli.add_argument("--at", help="effective UTC time (default current minute); use tick to advance explicitly")
    sub = cli.add_subparsers(dest="op", required=True)
    specs = {
        'asset': ('register one serialized item', ['serial']),
        'kit': ('define a fixed kit from existing assets', ['name', 'items+']),
        'reserve': ('reserve one asset or kit', ['key', 'person', 'target', 'start', 'end']),
        'adjust': ('atomically reschedule an open reservation', ['key', 'start', 'end']),
        'cancel': ('release a reservation or withdraw from queue', ['key']),
        'checkout': ('hand over every item on the reservation', ['key']),
        'return': ('accept one item from an open checkout', ['key', 'serial']),
        'quarantine': ('remove an item from service', ['serial', 'reason']),
        'repair': ('release a repaired item', ['serial']),
        'tick': ('advance time and reconcile waiting/overdue bookings', []),
        'find-slot': ('find all whole-kit start ranges for a duration', ['target','duration','start','end']),
        'plan': ('save a named availability snapshot; revise with --revision N', ['name','target','duration','start','end']),
        'show-plan': ('reopen a saved snapshot without recomputing it', ['name']),
        'book-plan': ('reserve the saved earliest slot after revalidation', ['name','revision','key','person']),
        'report': ('show holdings, repair, reservations and wait reasons', []),
        'audit': ('show committed operations and their consequences', []),
        'export': ('export a versioned JSON backup to a new file', ['file']),
        'import': ('restore a verified JSON backup into an empty counter', ['file']),
    }
    for op, (help_text, fields) in specs.items():
        cmd = sub.add_parser(op, help=help_text, description=help_text)
        for field in fields:
            if field.endswith('+'):
                cmd.add_argument(field[:-1], nargs='+')
            else:
                cmd.add_argument(field, type=int if field in ('duration', 'revision') else str)
        if op == 'plan':
            cmd.add_argument('--revision', type=int, default=0, help='expected current revision (0 creates)')
        if op == 'asset':
            cmd.add_argument('--clean', type=int, default=0, help="post-return turnaround in minutes")
        if op == 'reserve':
            cmd.add_argument('--wait', action='store_true', help="join queue if a member is unavailable")
        if op == 'return':
            cmd.add_argument('--damage', help="reason for repair quarantine")
    return cli


def replay(rows):
    need(isinstance(rows, list), "records must be an array")
    counter = Counter()
    for number, record in enumerate(rows, 1):
        try:
            need(isinstance(record, dict) and set(record) == {'at','op','args','events'}, "invalid record keys")
            events = counter.apply(record['at'], record['op'], record['args'])
            need(events == record['events'], "recorded effects differ from replay")
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
            raise ValueError(f"invalid record {number}: {exc}") from exc
    return counter


def backup(path, rows):
    target = Path(path)
    # Publish only after flush, using link so an existing backup is never overwritten.
    with tempfile.NamedTemporaryFile(dir=target.parent, mode='w', encoding='utf-8', delete=False) as temp:
        name = temp.name
        try:
            json.dump(dict(format=FORMAT, records=rows), temp, ensure_ascii=False, indent=2)
            temp.write('\n')
            temp.flush()
            os.fsync(temp.fileno())
            os.link(name, target)
        finally:
            os.unlink(name)


def execute(options):
    args = vars(options).copy()
    db, op, at = (args.pop(field) for field in ('db','op','at'))
    if op in ('audit','report','export','import','find-slot','show-plan'):
        need(at is None, "use tick to advance time before reporting or exporting")
    with Journal(db) as ledger:
        rows = ledger.records()
        if op == 'import':
            need(not rows, "restore requires an empty counter")
            data = json.loads(Path(args['file']).read_text(encoding='utf-8'))
            need(isinstance(data, dict) and data.get('format') == FORMAT and 'records' in data, "invalid backup format")
            replay(data['records'])
            for record in data['records']:
                ledger.append(record)
            return dict(restored=len(data['records']))
        counter = replay(rows)
        if op == 'find-slot':
            return counter.find_slot(**args)
        if op == 'show-plan':
            name = args['name']
            need(name in counter.plans, f'unknown plan: {name}')
            return counter.plans[name]
        if op == 'report':
            return counter.report()
        if op == 'audit':
            return rows
        if op == 'export':
            backup(args['file'], rows)
            return dict(exported=len(rows))
        at = at or datetime.now(timezone.utc).replace(second=0,microsecond=0).isoformat(timespec='minutes')
        events = counter.apply(at, op, args)
        record = dict(at=at, op=op, args=args, events=events)
        ledger.append(record)
        return dict(sequence=len(rows)+1, **record)


if __name__ == '__main__':
    try:
        print(json.dumps(execute(parser().parse_args()), ensure_ascii=False, indent=2))
    except (sqlite3.Error, ValueError, OSError, OverflowError) as error:
        print(f"asset-turn: {error}", file=sys.stderr)
        sys.exit(2)
