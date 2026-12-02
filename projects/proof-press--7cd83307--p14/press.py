#!/usr/bin/env python3
"""Compile a permutation print score or rehearse its inverse ledger."""
import argparse
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys
import tempfile

from artwork import legend, proof, repeat
from score import Parser, apply, compile_rows, identity, notation, power


def short_string(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f'{label} must be printable text of 1–{limit} characters')
    return value


def color(value):
    if not isinstance(value, str) or not re.fullmatch('#[0-9A-Fa-f]{6}', value):
        raise ValueError('paper and ink require #RRGGBB colours')


def validate(d):
    if not isinstance(d, dict):
        raise ValueError('score file must be a JSON object')
    short_string(d.get('title'), 'title', 30)
    short_string(d.get('edition'), 'edition', 48)
    color(d.get('paper'))
    tiles, stages = d.get('tiles'), d.get('score')
    if not isinstance(tiles, list) or not 2 <= len(tiles) <= 12:
        raise ValueError('supply 2–12 tiles')
    if not isinstance(stages, list) or not 1 <= len(stages) <= 16:
        raise ValueError('supply 1–16 score stages')
    for tile in tiles:
        if not isinstance(tile, dict):
            raise ValueError('tile must be an object')
        short_string(tile.get('glyph'), 'tile glyph', 1)
        color(tile.get('ink'))
        for key, values in [('turn', (0, 1)), ('bands', range(2, 7))]:
            if type(tile.get(key)) is not int or tile[key] not in values:
                raise ValueError(f'tile {key} must be in {list(values)}')
    if len({t['glyph'] for t in tiles}) != len(tiles):
        raise ValueError('tile glyphs must be distinct')
    moves, marks = [], set()
    for stage in stages:
        if not isinstance(stage, dict):
            raise ValueError('stage must be an object')
        mark = short_string(stage.get('mark'), 'stage mark', 3)
        if not re.fullmatch('[A-Za-z0-9]{1,3}', mark) or mark in marks:
            raise ValueError('stage marks must be distinct alphanumeric codes')
        marks.add(mark)
        try:
            moves.append(Parser(stage.get('move'), len(tiles)).parse())
        except ValueError as exc:
            raise ValueError(f'stage {mark}: {exc}') from exc
    return moves


def numbers(row):
    return ' '.join(str(x + 1) for x in row)


def build(path, dest):
    if dest.exists():
        raise ValueError(f'output already exists: {dest}; choose a new directory')
    raw = path.read_bytes()
    data = json.loads(raw)
    moves = validate(data)
    period, rows = compile_rows(moves)
    digest = hashlib.sha256(raw).hexdigest()
    ledger = StringIO(newline='')
    writer = csv.writer(ledger, lineterminator='\n')
    writer.writerow(['row', 'pass', 'stage', 'from_ids', 'to_ids', 'forward', 'inverse'])
    for row in rows:
        move = moves[row.stage]
        writer.writerow([row.i, row.i // len(moves) + 1, data['score'][row.stage]['mark'],
                         numbers(row.before), numbers(row.after), notation(move), notation(power(move, -1))])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp, 'edition')
        out.mkdir()
        (out / 'source.json').write_bytes(raw)
        (out / 'ledger.csv').write_text(ledger.getvalue(), encoding='utf-8')
        (out / 'repeat.svg').write_text(repeat(data, rows), encoding='utf-8')
        (out / 'inverse-key.svg').write_text(legend(data, moves, digest), encoding='utf-8')
        for page, sheet in enumerate(proof(data, rows, period, digest), 1):
            (out / f'proof-{page:02}.svg').write_text(sheet, encoding='utf-8')
        out.rename(dest)
    print(f'{len(rows)} rows · {period} passes · {page} A4 sheets · {dest}')


def read_ids(cell, n):
    try:
        row = tuple(int(s) - 1 for s in cell.split())
    except (AttributeError, ValueError):
        raise ValueError('ledger rows require space-separated tile numbers') from None
    if tuple(sorted(row)) != identity(n):
        raise ValueError('ledger row must contain each tile exactly once')
    return row


def rewind(path):
    with path.open(encoding='utf8', newline='') as f:
        lines = list(csv.DictReader(f))
    if not 1 <= len(lines) <= 240:
        raise ValueError('ledger must contain 1–240 changes')
    required = {'row', 'pass', 'stage', 'from_ids', 'to_ids', 'forward', 'inverse'}
    if any(set(line) != required or any(v is None for v in line.values()) for line in lines):
        raise ValueError('ledger header or field count is invalid')
    n = len(lines[0]['from_ids'].split())
    if not 2 <= n <= 12:
        raise ValueError('ledger must use 2–12 tiles')
    start = identity(n)
    row = start
    for i in reversed(range(len(lines))):
        item = lines[i]
        try:
            if int(item['row']) != i or read_ids(item['to_ids'], n) != row:
                raise ValueError('broken row order or closure')
            inv = Parser(item['inverse'], n).parse()
            fwd = Parser(item['forward'], n).parse()
            before = read_ids(item['from_ids'], n)
            if apply(inv, row) != before or power(fwd, -1) != inv:
                raise ValueError('inverse does not match recorded move')
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f'ledger row {i}: {exc}') from exc
        row = before
    if row != start:
        raise ValueError('ledger did not unwind to rounds')
    print(f'{len(lines)} inverse steps → {numbers(row)}')


def main(argv=None):
    app = argparse.ArgumentParser(description=__doc__)
    cmds = app.add_subparsers(dest='action', required=True)
    c = cmds.add_parser('build', help='compile a score to a new edition directory')
    c.add_argument('score', type=Path)
    c.add_argument('output', type=Path)
    u = cmds.add_parser('rewind', help='check every inverse from closure to start')
    u.add_argument('ledger', type=Path)
    args = app.parse_args(argv)
    try:
        if args.action == 'build':
            build(args.score, args.output)
        else:
            rewind(args.ledger)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        print(f'press: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
