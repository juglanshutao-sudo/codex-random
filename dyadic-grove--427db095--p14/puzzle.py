"""Create and solve rack-limited dyadic grafting challenges."""
from fractions import Fraction
from itertools import combinations
import shlex

from dyadic import LIMIT, stalk_value
from grove import compose, plant
from play import Match, interact, write_json


class Puzzle:
    def __init__(self, spec):
        if not isinstance(spec, dict) or spec.get('format') != 'grove-puzzle/1':
            raise ValueError('expected a grove-puzzle/1 challenge')
        self.base = spec.get('base')
        self.rack = spec.get('rack')
        self.budget = spec.get('budget')
        target = spec.get('target')
        if not isinstance(self.base, str) or not set(self.base) <= {'B', 'R'} or len(self.base) > LIMIT:
            raise ValueError('base must be a B/R word or empty')
        if not isinstance(self.rack, list) or not 1 <= len(self.rack) <= 12:
            raise ValueError('supply 1 to 12 rack stems')
        if any(not isinstance(w, str) or not 1 <= len(w) <= LIMIT or not set(w) <= {'B','R'}
               for w in self.rack):
            raise ValueError('rack stems must be nonempty B/R words of up to 128 edges')
        if type(self.budget) is not int or not 1 <= self.budget <= LIMIT - len(self.base):
            raise ValueError('budget must be positive and fit the board with its base')
        if not isinstance(target, str):
            raise ValueError('target must be an exact number written as a string')
        try:
            self.target = Fraction(target)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError('invalid exact target') from exc
        den = self.target.denominator
        if den & (den - 1):
            raise ValueError('target needs a power-of-two denominator')
        self.base_value = stalk_value(self.base)
        self.values = [stalk_value(w) for w in self.rack]
        self.selected = set()
        self.solutions = []
        for count in range(1, len(self.rack) + 1):
            for choice in combinations(range(len(self.rack)), count):
                if self.cost(choice) <= self.budget and self.value(choice) == self.target:
                    self.solutions.append(frozenset(choice))
        if not self.solutions:
            raise ValueError('no nonempty exact solution within this edge budget')
        self.solutions.sort(key=lambda choice: (self.cost(choice), len(choice), sorted(choice)))

    def cost(self, indices):
        return sum(len(self.rack[i]) for i in indices)

    def value(self, indices):
        return self.base_value + sum((self.values[i] for i in indices), Fraction())

    def complete(self):
        return bool(self.selected) and self.value(self.selected) == self.target

    def choose(self, label, taking):
        index = ord(label.upper()) - ord('A') if len(label) == 1 and label.isascii() else -1
        if not 0 <= index < len(self.rack):
            raise ValueError('unknown stem letter')
        if taking:
            if index in self.selected:
                raise ValueError('stem already attached')
            if self.cost(self.selected | {index}) > self.budget:
                raise ValueError('that graft exceeds the edge budget')
            self.selected.add(index)
        else:
            if index not in self.selected:
                raise ValueError('stem is already on the rack')
            self.selected.remove(index)

    def hint(self):
        if self.complete():
            return 'Exact. Seal the grove or play it.'
        for solution in self.solutions:
            if self.selected <= solution:
                next_id = min(solution - self.selected)
                return f'Try take {chr(65 + next_id)}. An exact finish fits.'
        # Suggest one reversible step toward a closest feasible solution.
        nearest = min(self.solutions, key=lambda s: len(self.selected - s))
        index = min(self.selected - nearest)
        return f'No finish from these grafts. Try drop {chr(65 + index)}.'

    def board(self):
        if not self.complete():
            raise ValueError('reach the exact target before sealing or playing')
        board = compose([plant(self.base)] + [plant(self.rack[i]) for i in sorted(self.selected)])
        if board.value(board.full) != self.target:
            raise ArithmeticError('grafted graph did not verify at target')
        return board


def show(puzzle):
    value = puzzle.value(puzzle.selected)
    cost = puzzle.cost(puzzle.selected)
    print(f'\nGRAFT BENCH   /   target {puzzle.target}')
    print(f'Base {puzzle.base or "(empty)"} = {puzzle.base_value}')
    print(f'Now {value}  /  gap {puzzle.target - value}')
    print(f'Edges used {cost} of {puzzle.budget}')
    print('    stem     value   edges')
    for i, word in enumerate(puzzle.rack):
        mark = '+' if i in puzzle.selected else ' '
        print(f'{mark} {chr(65+i)} {word:<8} {str(puzzle.values[i]):>5}   {len(word):>3}')
    if puzzle.complete():
        best = puzzle.cost(puzzle.solutions[0])
        print(f'Exact!  Used {cost}. Best possible: {best}.')
        print('seal FILE / play B|R / drop LETTER')
    else:
        print('take LETTER / drop LETTER / hint')
    print('reset / quit')


def solve(puzzle):
    show(puzzle)
    while True:
        try:
            words = shlex.split(input('graft> '))
            if not words:
                continue
            cmd, *args = words
            if cmd == 'quit' and not args:
                return
            if cmd == 'hint' and not args:
                print(puzzle.hint())
                continue
            if cmd == 'reset' and not args:
                puzzle.selected.clear()
            elif cmd in ('take', 'drop') and len(args) == 1:
                puzzle.choose(args[0], cmd == 'take')
            elif cmd == 'seal' and len(args) == 1:
                board = puzzle.board()
                write_json(args[0], board.dump())
                print(f'Sealed {args[0]}  /  verified {board.value(board.full)}')
                continue
            elif cmd == 'play' and len(args) == 1:
                interact(Match(puzzle.board(), args[0].upper()))
            else:
                raise ValueError('use take LETTER, drop LETTER, hint, reset, seal FILE, play B|R or quit')
            show(puzzle)
        except EOFError:
            print()
            return
        except (ValueError, OSError) as error:
            print(f'Could not apply: {error}')
