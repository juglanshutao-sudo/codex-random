"""Spore Toll. A deterministic two-colony pencil puzzle."""
import argparse
from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
import random
import sys


def require(test, message):
    if not test:
        raise ValueError(message)


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


@dataclass(frozen=True)
class State:
    player: int
    rival: int
    enzyme: int


class Board:
    def __init__(self, data):
        keys = {'title', 'width', 'cells', 'priority', 'enzyme'}
        require(isinstance(data, dict) and set(data) == keys, "invalid board fields")
        self.data = data
        self.width, self.cells = data['width'], data['cells']
        self.order = data['priority']
        require(type(data['title']) is str and 0 < len(data['title']) <= 42 and
                data['title'].isascii() and data['title'].isprintable(), "invalid title")
        require(type(self.width) is int and 3 <= self.width <= 5, "width must be 3..5")
        require(isinstance(self.cells, str) and 9 <= len(self.cells) <= 20 and
                len(self.cells) % self.width == 0, "invalid board area")
        require(type(data['enzyme']) is int and 1 <= data['enzyme'] <= 9, "invalid enzyme")
        require(set(self.cells) <= set('PRF.~+#') and self.cells.count('P') == 1 and
                self.cells.count('R') == 1 and 'F' in self.cells, "invalid cell legend or starts")
        nodes = [i for i, c in enumerate(self.cells) if c not in '#PR']
        require(isinstance(self.order, list) and all(type(i) is int for i in self.order)
                and sorted(self.order) == nodes, "priority must list every claimable cell once")
        self.goals = sum(1 << i for i in nodes if self.cells[i] == 'F')
        self.playable = sum(1 << i for i in nodes)
        self.neighbors = []
        for i in range(len(self.cells)):
            x, y = i % self.width, i // self.width
            self.neighbors.append(sum(1 << j for j in nodes
                                      if abs(x-j % self.width)+abs(y-j//self.width) == 1))
        self.start = State(1 << self.cells.index('P'), 1 << self.cells.index('R'), data['enzyme'])

    def coord(self, i):
        return chr(65 + i % self.width) + str(1 + i // self.width)

    def index(self, coord):
        for i in range(len(self.cells)):
            if coord.upper() == self.coord(i):
                return i
        raise ValueError(f"unknown coordinate {coord}")

    def frontier(self, colony, occupied):
        adjacent = 0
        for i in bits(colony):
            adjacent |= self.neighbors[i]
        return adjacent & ~occupied

    def won(self, state):
        return state.player & self.goals == self.goals

    def moves(self, state):
        if self.won(state) or state.rival & self.goals:
            return
        frontier = self.frontier(state.player, state.player | state.rival)
        for i in bits(frontier):
            if state.enzyme >= self.cost(i):
                yield i

    def cost(self, i):
        return 2 if self.cells[i] == '~' else 1

    def advance(self, state, i):
        require(i in self.moves(state), "illegal move (occupied, unaffordable, terminal or disconnected)")
        player = state.player | 1 << i
        energy = state.enzyme - self.cost(i) + (3 if self.cells[i] == '+' else 0)
        rival = state.rival
        reply = None
        if player & self.goals != self.goals:
            options = self.frontier(rival, player | rival)
            reply = next((j for j in self.order if options & (1 << j)), None)
            if reply is not None:
                rival |= 1 << reply
        return State(player, rival, energy), reply

    def solve(self, initial=None):
        start = self.start if initial is None else initial
        queue = deque([start])
        previous = {start: None}
        while queue:
            state = queue.popleft()
            if self.won(state):
                path = []
                while previous[state] is not None:
                    state, move = previous[state]
                    path.append(move)
                return path[::-1]
            for i in self.moves(state):
                after, _ = self.advance(state, i)
                if after not in previous:
                    previous[after] = state, i
                    queue.append(after)
        return None

    def opening_report(self):
        return {self.coord(i): self.solve(self.advance(self.start, i)[0]) is not None
                for i in self.moves(self.start)}

    def hint(self, route, reveal=False):
        """Assess the current pencil position; reveal at most one move on request."""
        states = [self.start]
        for move in route:
            states.append(self.advance(states[-1], move)[0])
        state = states[-1]
        if self.won(state):
            return dict(status='won')
        path = self.solve(state)
        if path is None:
            for turn in range(len(states)-2, -1, -1):
                if self.solve(states[turn]) is not None:
                    return dict(status='cannot_win', rewind_to_completed_turn=turn)
            return dict(status='board_has_no_win')
        legal = list(self.moves(state))
        viable = sum(self.solve(self.advance(state, i)[0]) is not None for i in legal)
        advice = dict(status='in_play', legal_choices=len(legal), winning_choices=viable)
        if reveal:
            after, reply = self.advance(state, path[0])
            advice.update(move=self.coord(path[0]), enzyme_after=after.enzyme,
                          rival_reply=self.coord(reply) if reply is not None else None)
        return advice

    def replay(self, route):
        result = []
        state = self.start
        for i in route:
            state, rival = self.advance(state, i)
            result.append(dict(move=self.coord(i), rival=self.coord(rival) if rival is not None else None,
                               enzyme=state.enzyme))
        return dict(turns=result, won=self.won(state),
                    legal=[self.coord(i) for i in self.moves(state)])


def generate(seed, tier):
    rng = random.Random(seed)
    width = 4 if tier == 1 else 5
    size = width * 4
    for attempt in range(4000):
        cells = rng.choices('.~+#', weights=(5, 2, 4, 1), k=size)
        start, rival, *goals = rng.sample(range(size), 4 if tier < 3 else 5)
        cells[start], cells[rival] = 'P', 'R'
        for goal in goals:
            cells[goal] = 'F'
        order = [i for i,c in enumerate(cells) if c not in '#PR']
        rng.shuffle(order)
        board = Board(dict(title=f"Culture {seed}", width=width, cells=''.join(cells),
                           priority=order, enzyme=4 if tier == 1 else 3))
        solution = board.solve()
        if solution is None or len(solution) < 2+tier:
            continue
        choices = board.opening_report()
        if len(choices) >= 2 and (tier == 1 or not all(choices.values())):
            return board
    raise ValueError("generation budget exhausted; try another seed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    gen = sub.add_parser('generate')
    gen.add_argument('seed', type=int)
    gen.add_argument('--tier', type=int, choices=(1,2,3), default=2)
    for name in ['solve','replay','hint','print']:
        p = sub.add_parser(name)
        p.add_argument('board', type=Path)
        if name in ('replay','hint'):
            p.add_argument('moves', nargs='*')
        if name == 'hint':
            p.add_argument('--reveal', action='store_true')
        if name == 'print':
            p.add_argument('pdf', type=Path)
    args = parser.parse_args()
    if args.command == 'generate':
        value = generate(args.seed,args.tier).data
    else:
        board = Board(json.loads(args.board.read_text(encoding='utf8')))
        if args.command == 'print':
            from edition import print_edition
            require(args.pdf.resolve() != args.board.resolve(), "choose a separate output file")
            print_edition([board],args.pdf)
            return
        if args.command == 'hint':
            value = board.hint([board.index(c) for c in args.moves], args.reveal)
        elif args.command == 'replay':
            value = board.replay([board.index(c) for c in args.moves])
        else:
            solution = board.solve()
            require(solution is not None, "no winning route")
            value = dict(**board.replay(solution), openings=board.opening_report())
    print(json.dumps(value,indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,ImportError) as e:
        sys.exit(f"spore: {e}")
