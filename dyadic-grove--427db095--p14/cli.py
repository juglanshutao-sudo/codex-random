"""Dyadic Grove — construct, balance and play finite red-blue games."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

from dyadic import make_word
from grove import Board, balance, compose, plant
from play import Match, display, interact, read_json, replay, write_json
from puzzle import Puzzle, solve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    p = commands.add_parser('play', help='play a board or resume a verified save')
    p.add_argument('file', nargs='?', default=str(Path(__file__).parent / 'examples/half-step.grove'))
    p.add_argument('--first', choices=['B', 'R'], help='opening player for a new game')
    p = commands.add_parser('replay', help='verify a saved transcript and display all moves')
    p.add_argument('file')
    p = commands.add_parser('show', help='inspect a board')
    p.add_argument('file')
    p = commands.add_parser('make', help='grow a stalk of the requested exact value')
    p.add_argument('target', help='negative fraction: use -- before it')
    p.add_argument('output')
    p = commands.add_parser('sum', help='join independent boards at their grounds')
    p.add_argument('output')
    p.add_argument('boards', nargs='+')
    p = commands.add_parser('balance', help='add one stalk to BASE to equal the value of REFERENCE')
    p.add_argument('base')
    p.add_argument('reference')
    p.add_argument('output')
    p = commands.add_parser('puzzle', help='solve a rack-limited grafting challenge')
    p.add_argument('file', nargs='?', default=str(Path(__file__).parent / 'examples/switchback.puzzle'))
    p = commands.add_parser('forge', help='author a solvable grafting challenge')
    p.add_argument('output')
    p.add_argument('--base', default='', help='fixed starting stalk, read ground up')
    p.add_argument('--target', required=True, help='exact goal, e.g. --target=-3/8')
    p.add_argument('--budget', required=True, type=int, help='maximum added edge count')
    p.add_argument('--rack', required=True, nargs='+', help='available B/R stalks')
    args = parser.parse_args()

    def board(path):
        return Board.read(read_json(path))

    if args.cmd == 'puzzle':
        solve(Puzzle(read_json(args.file)))
    elif args.cmd == 'forge':
        spec = {'format': 'grove-puzzle/1', 'base': args.base, 'target': args.target,
                'budget': args.budget, 'rack': args.rack}
        Puzzle(spec)
        write_json(args.output, spec)
        print(f'Challenge saved: {args.output}. An exact finish exists.')
    elif args.cmd == 'play':
        data = read_json(args.file)
        if isinstance(data, dict) and data.get('format') == 'grove-match/1':
            if args.first:
                raise ValueError('save records its first player; use reset B or reset R in play')
            game = Match.restore(data)
        else:
            game = Match(Board.read(data), args.first or 'B')
        interact(game)
    elif args.cmd == 'replay':
        replay(Match.restore(read_json(args.file)))
    elif args.cmd == 'show':
        display(Match(board(args.file)))
    elif args.cmd == 'make':
        word = make_word(Fraction(args.target))
        out = plant(word)
        write_json(args.output, out.dump())
        print(f'Ground up: {word or "(empty)"}   /   value {out.value(out.full)}')
    elif args.cmd == 'sum':
        inputs = [board(path) for path in args.boards]
        out = compose(inputs)
        write_json(args.output, out.dump())
        print(' + '.join(f'({b.value(b.full)})' for b in inputs) + f' = {out.value(out.full)}')
    elif args.cmd == 'balance':
        out, certificate = balance(board(args.base), board(args.reference))
        write_json(args.output, out.dump())
        print(json.dumps(certificate, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, ZeroDivisionError) as error:
        sys.exit(f'grove: {error}')
