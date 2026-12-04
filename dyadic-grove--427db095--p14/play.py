"""Human-vs-human and assisted play, with self-verifying move transcripts."""
import json
import os
import shlex
import shutil
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from grove import Board, bits

OTHER = {'B': 'R', 'R': 'B'}
PLAYER = {'B': 'BLUE', 'R': 'RED'}


def read_json(path):
    with open(path, encoding='utf-8') as stream:
        return json.load(stream)


def write_json(path, data):
    dest = Path(path)
    temp = None
    try:
        with NamedTemporaryFile(mode='w', dir=dest.parent, encoding='utf-8', delete=False) as stream:
            temp = Path(stream.name)
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
        temp.replace(dest)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


class Match:
    def __init__(self, board, first='B'):
        if first not in ('B', 'R'):
            raise ValueError('first player must be B or R')
        self.board = board
        self.first = self.side = first
        self.mask = board.full
        self.log = []
        self.previous = []

    def legal(self):
        return [i for i in bits(self.mask) if self.board.edges[i].color == self.side]

    def play(self, edge_id):
        i = self.board.by_id.get(edge_id)
        if i is None or i not in self.legal():
            raise ValueError(f'{edge_id} is not a live {PLAYER[self.side]} edge')
        before = self.mask
        after = self.board.cut(before, i)
        fell = (before ^ after) & ~(1 << i)
        record = {'side': self.side, 'cut': edge_id,
                  'fell': [self.board.edges[j].id for j in bits(fell)],
                  'before': str(self.board.value(before)), 'after': str(self.board.value(after))}
        self.previous.append(before)
        self.log.append(record)
        self.mask, self.side = after, OTHER[self.side]
        return record

    def undo(self):
        if not self.log:
            raise ValueError('at the opening position')
        self.mask = self.previous.pop()
        self.side = self.log.pop()['side']

    def best(self):
        choices = self.legal()
        if not choices:
            raise ValueError('game over; this player has no move')
        fn = max if self.side == 'B' else min
        return fn(choices, key=lambda i: self.board.value(self.board.cut(self.mask, i)))

    def save(self):
        return {'format': 'grove-match/1', 'board': self.board.dump(), 'first': self.first,
                'moves': self.log}

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict) or data.get('format') != 'grove-match/1':
            raise ValueError('expected a grove-match/1 save')
        board = Board.read(data.get('board'))
        game = cls(board, data.get('first'))
        moves = data.get('moves')
        if not isinstance(moves, list) or len(moves) > len(board.edges):
            raise ValueError('invalid moves')
        for n, expected in enumerate(moves, start=1):
            if not isinstance(expected, dict) or not isinstance(expected.get('cut'), str):
                raise ValueError(f'invalid move {n}')
            if game.play(expected['cut']) != expected:
                raise ValueError(f'move {n} fails replay verification')
        return game


def ink(text, color):
    if sys.stdout.isatty() and 'NO_COLOR' not in os.environ:
        return f'\033[38;5;{color}m{text}\033[0m'
    return text


def result(value):
    return 'side to move loses' if value == 0 else ('Blue advantage' if value > 0 else 'Red advantage')


def display(game):
    b, mask = game.board, game.mask
    value = b.value(mask)
    print(f'\nDYADIC GROVE   /   move {len(game.log)}')
    print(f'Value {value}  |  {result(value)}')
    width = min(shutil.get_terminal_size((78, 24)).columns, 88)
    print('─' * max(8, width - 1))
    stacks = []
    general = []
    for component in b.components(mask):
        path = b.path(component)
        if path is None:
            general.append(component)
            continue
        column = []
        for index in reversed(path):
            edge = b.edges[index]
            column.append((f'│ {edge.color}  {edge.id}', 81 if edge.color == 'B' else 210))
        column.append((f'┴─ {b.value(component)}', 248))
        stacks.append(column)
    # Align ground lines across the page, with a single stack per narrow row.
    while stacks:
        row = [stacks.pop(0)]
        lengths = [max(len(s) for s, _ in row[0]) + 4]
        while stacks:
            size = max(len(s) for s, _ in stacks[0]) + 4
            if sum(lengths) + size > width - 2:
                break
            row.append(stacks.pop(0))
            lengths.append(size)
        height = max(map(len, row))
        for k in range(height):
            line = []
            for col, size in zip(row, lengths):
                ix = k - (height - len(col))
                s, tint = col[ix] if ix >= 0 else ('', 0)
                line.append(ink(s, tint) + ' ' * max(0, size - len(s)))
            print('  ' + ''.join(line).rstrip())
    for comp in general:
        print(f'  Joined branches  /  {b.value(comp)}')
        for i in bits(comp):
            edge = b.edges[i]
            print(f'  {edge.color}  {edge.id}   {edge.u} -- {edge.v}')
        print(f'  Ground = {b.ground}')
    if not mask:
        print('  ┴─ bare ground')
    legal = game.legal()
    if legal:
        print(f'{PLAYER[game.side]} to move')
        print('  ' + '  |  '.join('cut ' + b.edges[i].id for i in legal))
    else:
        print(f'{PLAYER[game.side]} has no cut. {PLAYER[OTHER[game.side]]} wins.')


def describe(record, n):
    return (f'{n:02}  {PLAYER[record["side"]]} cut {record["cut"]}  /  '
            f'{record["before"]} -> {record["after"]}\n'
            f'    Fell: {", ".join(record["fell"]) or "none"}')


def replay(game):
    check = Match.restore(game.save())
    print(f'Opening {check.board.value(check.board.full)}  /  {PLAYER[check.first]} first')
    for n, record in enumerate(check.log, start=1):
        print(describe(record, n))
    print(f'Verified {len(check.log)} moves.')
    display(check)


def print_rules():
    print('Take turns. Blue cuts a B edge, Red cuts an R edge.')
    print('After each cut, all edges with no path to the ground fall.')
    print('If your turn starts with no legal cut, you lose.')


def interact(game):
    print_rules()
    print('Use cut ID.  hint / auto / undo')
    print('save FILE / replay / workshop / help')
    display(game)
    while True:
        try:
            words = shlex.split(input('grove> '))
        except EOFError:
            print()
            return
        except ValueError as error:
            print(f'Could not read command: {error}')
            continue
        if not words:
            continue
        cmd, *args = words
        try:
            if cmd == 'quit' and not args:
                return
            if cmd == 'help' and not args:
                print_rules()
                print('cut ID / hint / auto / undo / board')
                print('save FILE / replay / reset B|R / quit')
                print('workshop: make, sum, balance and load')
                continue
            if cmd == 'workshop' and not args:
                print('From your shell, run python -B cli.py with:')
                print('  puzzle [FILE]        solve a graft')
                print('  forge --help         author a puzzle')
                print('  make TARGET OUT      grow a stalk')
                print('  sum OUT BOARD ...    join groves')
                print('  balance BASE REF OUT match REF')
                print('  play BOARD           start a game')
                print('  play SAVE            resume a save')
                print('  replay SAVE          verify history')
                continue
            if cmd == 'save' and len(args) == 1:
                write_json(args[0], game.save())
                print('Saved ' + args[0])
                continue
            if cmd == 'replay' and not args:
                replay(game)
                continue
            if cmd == 'hint' and not args:
                i = game.best()
                v = game.board.value(game.board.cut(game.mask, i))
                winning = v >= 0 if game.side == 'B' else v <= 0
                print(f'Try cut {game.board.edges[i].id} -> {v}. ' +
                      ('Wins with perfect play.' if winning else 'No forced win from here.'))
                continue
            if cmd == 'undo' and not args:
                game.undo()
            elif cmd == 'reset' and len(args) == 1:
                game = Match(game.board, args[0].upper())
            elif cmd == 'board' and not args:
                pass
            else:
                if cmd == 'auto' and not args:
                    edge_id = game.board.edges[game.best()].id
                elif cmd == 'cut' and len(args) == 1:
                    edge_id = args[0]
                elif not args and cmd in game.board.by_id:
                    edge_id = cmd
                else:
                    raise ValueError('unknown command or edge; type help')
                record = game.play(edge_id)
                print(describe(record, len(game.log)))
            display(game)
        except (ValueError, OSError) as error:
            print(f'Could not apply: {error}')
