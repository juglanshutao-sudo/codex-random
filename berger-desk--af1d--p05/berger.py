#!/usr/bin/env python3
"""Build and audit individual Berger round-robin sheets (Python 3.10+)."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


class InputError(ValueError):
    """The CSV cannot be read as a roster or board sheet."""


def read_csv(path, columns):
    """Yield physical record start line and cells, accepting BOM and quoted fields."""
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, strict=True)
        try:
            header = next(reader, [])
            if sorted(header) != sorted(columns):
                raise InputError(f'{path}: expected header {",".join(columns)}')
            while True:
                line = reader.line_num + 1
                record = next(reader, None)
                if record is None:
                    break
                if not record:
                    continue
                if len(record) != len(header):
                    raise InputError(f'{path}:{line}: expected {len(header)} columns, got {len(record)}')
                yield line, dict(zip(header, (cell.strip() for cell in record)))
        except csv.Error as error:
            raise InputError(f'{path}:{reader.line_num}: {error}') from error


def integer(text):
    if not (text.isascii() and text.isdigit() and 1 <= len(text) <= 4):
        raise ValueError('expected a positive integer')
    return int(text)


def read_roster(path):
    names = {}
    for line, row in read_csv(path, ('seed', 'name')):
        try:
            seed = integer(row['seed'])
        except ValueError as error:
            raise InputError(f'{path}:{line}: invalid seed') from error
        name = row['name']
        if not (1 <= seed <= 16 and seed not in names and name and name.isprintable()):
            raise InputError(f'{path}:{line}: duplicate/out-of-range seed or invalid name')
        names[seed] = name
    if not (3 <= len(names) <= 16 and set(names) == set(range(1, len(names)+1))):
        raise InputError(f'{path}: supply 3–16 seeds numbered consecutively from 1')
    return dict(sorted(names.items()))


def schedule(players, cycles=1):
    """Map round numbers to (white, black) pairs; (seed, None) is a rest."""
    size = players + players % 2
    ring = size - 1
    first = []
    for offset in range(ring):
        pivot = (offset * (size // 2)) % ring
        fixed = (size, pivot + 1) if offset % 2 else (pivot + 1, size)
        boards = [fixed]
        for distance in range(1, size // 2):
            boards.append(((pivot + distance) % ring + 1, (pivot - distance) % ring + 1))
        first.append(boards)
    all_rounds = first
    if cycles == 2:
        swapped = first[:-2] + first[-2:][::-1]
        returns = [[(black, white) for white, black in boards] for boards in first]
        all_rounds = swapped + returns
    result = {}
    for rnd, boards in enumerate(all_rounds, 1):
        result[rnd] = [(min(w,b), None) if max(w,b) > players else (w,b) for w,b in boards]
    return result


def sheet(names, cycles):
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('round', 'white', 'black', 'result'))
    for rnd, boards in schedule(len(names), cycles).items():
        for white, black in boards:
            writer.writerow((rnd, white, black, 'BYE' if black is None else ''))


# Integer half-points, player-view crosstable mark and performance bucket.
RESULTS = {
    '1-0':       ((2, '1', 'wins'),      (0, '0', 'losses')),
    '0-1':       ((0, '0', 'losses'),    (2, '1', 'wins')),
    '1/2-1/2':   ((1, '½', 'draws'),     (1, '½', 'draws')),
    '1F-0F':     ((2, '+', 'forfeits'),  (0, '-', 'forfeits')),
    '0F-1F':     ((0, '-', 'forfeits'),  (2, '+', 'forfeits')),
    '0F-0F':     ((0, '0F', 'forfeits'), (0, '0F', 'forfeits')),
    '*':         ((0, '·', 'pending'),   (0, '·', 'pending')),
}


def points(half_points):
    return f'{half_points // 2}' + ('.5' if half_points % 2 else '')


def tally(names, records):
    scores = {seed: dict(seed=seed, name=name, half_points=0, wins=0, draws=0,
                         losses=0, forfeits=0, pending=0, byes=0)
              for seed, name in names.items()}
    matrix = {seed: {other: [] for other in names if other != seed} for seed in names}
    pending = 0
    for (rnd, white, black), result in sorted(records.items(), key=lambda item: item[0][0]):
        if black is None:
            scores[white]['byes'] += 1
            continue
        pending += result == '*'
        for player, opponent, color, score in zip((white,black), (black,white), 'WB', RESULTS[result]):
            halves, symbol, bucket = score
            scores[player]['half_points'] += halves
            scores[player][bucket] += 1
            matrix[player][opponent].append(color + symbol)
    ordered = sorted(scores.values(), key=lambda player: (-player['half_points'], player['seed']))
    previous = None
    for position, player in enumerate(ordered, 1):
        value = player.pop('half_points')
        if value != previous:
            rank = position
        player.update(points=points(value), rank=rank)
        previous = value
    return ordered, matrix, pending


def identity(white, black):
    return (white,) if black is None else tuple(sorted((white,black)))


def pairing(white, black):
    return f'{white} bye' if black is None else f'{white} White vs {black} Black'


def audit(names, path, cycles, require_final, timeline=False):
    expected = schedule(len(names), cycles)
    rounds = {rnd: {identity(w,b): (w,b) for w,b in boards} for rnd,boards in expected.items()}
    locations = defaultdict(list)
    for rnd, boards in rounds.items():
        for key in boards:
            locations[key].append(rnd)
    issues = []
    seen, occupied, records = {}, {}, {}

    def issue(code, message, line=None, rnd=None):
        issues.append(dict(code=code, line=line, round=rnd, message=message))

    for line, row in read_csv(path, ('round','white','black','result')):
        try:
            rnd = integer(row['round'])
            white = integer(row['white'])
            black = integer(row['black']) if row['black'] else None
        except ValueError:
            issue('invalid_id', 'Round and occupied seats must contain integers.', line)
            continue
        if rnd not in rounds or white not in names or (black is not None and black not in names):
            issue('out_of_range', 'Round or seed outside this tournament.', line, rnd)
            continue
        if white == black:
            issue('self_pair', f'Seed {white} occupies both colors.', line, rnd)
            continue
        key = identity(white, black)
        for seed in key:
            book = (rnd, seed)
            if book in occupied:
                issue('double_booked', f'Seed {seed} also appears on line {occupied[book]}.', line, rnd)
            occupied.setdefault(book, line)
        entry = (rnd, key)
        if entry in seen:
            issue('duplicate_pair', f'{pairing(white,black)} repeats line {seen[entry]}.', line, rnd)
        seen.setdefault(entry, line)
        if key not in rounds[rnd]:
            where = ', '.join(map(str,locations[key]))
            detail = f'Expected in round(s) {where}.' if where else 'No such bye in an even field.'
            issue('wrong_round' if where else 'unexpected_bye', f'{pairing(white,black)}. {detail}', line, rnd)
        elif rounds[rnd][key] != (white,black):
            issue('wrong_colors', f'Found {pairing(white,black)}. Expected {pairing(*rounds[rnd][key])}.', line, rnd)
        result = row['result'] or '*'
        if (black is None and result != 'BYE') or (black is not None and result not in RESULTS):
            issue('invalid_result', f'Invalid result {result!r} for {pairing(white,black)}.', line, rnd)
        records[(rnd,white,black)] = result

    for rnd, boards in rounds.items():
        for key, (w,b) in boards.items():
            if (rnd,key) not in seen:
                issue('missing_pair', f'Missing {pairing(w,b)}.', rnd=rnd)
    report = dict(status='invalid', cycles=cycles, players=len(names), rounds=len(rounds),
                  issues=issues, standings=None, crosstable=None, pending_games=None)
    if not issues:
        standings, matrix, pending = tally(names, records)
        report.update(status='provisional' if pending else 'final',
                      standings=standings, crosstable=matrix, pending_games=pending)
        if require_final and pending:
            for (rnd, white, black), result in records.items():
                if result == '*':
                    issue('pending_results', f'{pairing(white,black)} still needs a result.',
                          line=seen[rnd, identity(white, black)], rnd=rnd)
        if timeline:
            report['timeline'] = []
            for rnd in rounds:
                played = {k: v for k, v in records.items() if k[0] <= rnd}
                standings_at_round, _, missing = tally(names, played)
                report['timeline'].append(dict(round=rnd, pending=missing,
                    standings=[{k: player[k] for k in ('seed', 'rank', 'points')}
                               for player in standings_at_round]))
    return report


def render(report):
    print(f"Berger Desk | {report['players']} players | {report['rounds']} rounds | {report['status'].upper()}")
    for item in report['issues']:
        where = ' / '.join(label for label in (
            f"line {item['line']}" if item['line'] else '',
            f"round {item['round']}" if item['round'] else '') if label)
        print(f"  {where} [{item['code']}] {item['message']}")
    if report['standings'] is None:
        return
    print(f"Pending games: {report['pending_games']}\n")
    print('Rank  Seed  Points   W  D  L  Forfeits  Byes  Player')
    for p in report['standings']:
        print(f"{p['rank']:>4}  {p['seed']:>4}  {p['points']:>6}  {p['wins']:>2} {p['draws']:>2} {p['losses']:>2}"
              f"  {p['forfeits']:>8}  {p['byes']:>4}  {p['name']}")
    for point in report.get('timeline', []):
        positions = ', '.join(f"#{p['seed']} {p['points']}" for p in point['standings'])
        print(f"After round {point['round']} ({point['pending']} pending): {positions}")
    matrix = report['crosstable']
    width = 10 if report['cycles']==2 else 5
    print('\nOpponent by seed (W/B = color, · = pending, +/-/0F = forfeit)')
    print('Seed' + ''.join(str(seed).rjust(width) for seed in matrix))
    for seed, row in matrix.items():
        print(str(seed).rjust(4) + ''.join(('/'.join(row[other]) if other != seed else '—').rjust(width)
                                            for other in matrix))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('sheet', help='write an empty Berger sheet as CSV to stdout')
    check = commands.add_parser('audit', help='check a sheet and calculate standings')
    for command in (build, check):
        command.add_argument('roster', help='UTF-8 CSV containing seed,name')
        command.add_argument('--cycles', type=int, choices=(1,2), default=1)
    check.add_argument('rounds', help='UTF-8 round,white,black,result CSV')
    check.add_argument('--timeline', action='store_true', help='include cumulative standings after each round')
    check.add_argument('--json', action='store_true', help='emit a JSON report')
    check.add_argument('--require-final', action='store_true', help='fail if any game is pending')
    args = parser.parse_args()
    try:
        names = read_roster(args.roster)
        if args.command == 'sheet':
            sheet(names, args.cycles)
            return 0
        report = audit(names, args.rounds, args.cycles, args.require_final, args.timeline)
    except (ValueError, OSError) as error:
        if getattr(args, 'json', False):
            print(json.dumps(dict(status='input_error', message=str(error)), ensure_ascii=False))
        else:
            print(f'Berger Desk: {error}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render(report)
    return int(bool(report['issues']))


if __name__ == '__main__':
    raise SystemExit(main())
