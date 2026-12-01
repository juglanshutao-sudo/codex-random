"""Minimize deterministic finite automata and replay a shortest language difference."""
import argparse
from collections import defaultdict, deque
import json
from pathlib import Path
import sys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key!r}')
        result[key] = value
    return result


def strings(value, label, unique=True):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise ValueError(f'{label} must be an array of nonempty strings')
    if unique and len(set(value)) != len(value):
        raise ValueError(f'duplicate entries in {label}')
    return value


class DFA:
    def __init__(self, data):
        fields = {'alphabet', 'states', 'start', 'accept', 'transitions'}
        if not isinstance(data, dict) or set(data) != fields:
            raise ValueError('machine requires exactly alphabet, states, start, accept, transitions')
        self.states = set(strings(data['states'], 'states'))
        self.alphabet = tuple(sorted(strings(data['alphabet'], 'alphabet')))
        self.accept = set(strings(data['accept'], 'accept'))
        self.start = data['start']
        if not isinstance(self.start, str) or self.start not in self.states:
            raise ValueError('start must name a declared state')
        if not self.accept <= self.states:
            raise ValueError('unknown accepting state')
        self.rows = data['transitions']
        if not isinstance(self.rows, dict):
            raise ValueError('transitions must be an object')
        symbols = set(self.alphabet)
        for source, row in self.rows.items():
            if source not in self.states or not isinstance(row, dict):
                raise ValueError(f'invalid transition row {source!r}')
            for token, dest in row.items():
                if token not in symbols or not isinstance(dest, str) or dest not in self.states:
                    raise ValueError(f'invalid transition {source!r} on {token!r} to {dest!r}')

    def step(self, state, token):
        # JSON state names are strings. None is reserved for the implicit rejecting sink.
        return self.rows.get(state, {}).get(token)

    def replay(self, word):
        path = [self.start]
        for token in word:
            path.append(self.step(path[-1], token))
        return {'accepted': path[-1] in self.accept, 'states': path}


def reachable(machine):
    states = [machine.start]
    seen = set(states)
    for state in states:
        for token in machine.alphabet:
            dest = machine.step(state, token)
            if dest not in seen:
                seen.add(dest)
                states.append(dest)
    return states


def partition(machine, states):
    """Hopcroft refinement with symbol-indexed predecessor lists."""
    finals = set(states) & machine.accept
    others = set(states) - finals
    blocks = [group for group in (finals, others) if group]
    owner = {state: index for index, block in enumerate(blocks) for state in block}
    if len(blocks) == 1:
        return owner

    predecessors = {symbol: defaultdict(list) for symbol in machine.alphabet}
    for state in states:
        for symbol, index in predecessors.items():
            index[machine.step(state, symbol)].append(state)

    pending = {min(range(len(blocks)), key=lambda index: len(blocks[index]))}
    while pending:
        # This block can itself be split while processing an earlier symbol.
        splitter = tuple(blocks[pending.pop()])
        for index in predecessors.values():
            touched = defaultdict(set)
            for target in splitter:
                for source in index.get(target, ()):
                    touched[owner[source]].add(source)
            for original, inside in touched.items():
                outside = blocks[original]
                if len(inside) == len(outside):
                    continue
                outside.difference_update(inside)
                new = len(blocks)
                blocks.append(inside)
                for source in inside:
                    owner[source] = new
                # If the old block was due for processing, both halves are due.
                # Otherwise the smaller half suffices because the parent was processed.
                if original in pending or len(inside) <= len(outside):
                    pending.add(new)
                else:
                    pending.add(original)
    return owner


def minimize(machine):
    states = reachable(machine)
    groups = partition(machine, states)
    members = defaultdict(list)
    for q in states:
        members[groups[q]].append(q)
    # The first original state in BFS order yields a canonical quotient class order.
    names = {g: f'q{i}' for i, g in enumerate(members)}
    output = {'alphabet': list(machine.alphabet), 'states': list(names.values()), 'start': 'q0',
              'accept': [], 'transitions': {}}
    for group, original in members.items():
        q = original[0]
        name = names[group]
        if q in machine.accept:
            output['accept'].append(name)
        output['transitions'][name] = {
            a: names[groups[machine.step(q, a)]] for a in machine.alphabet
        }
    return {
        'machine': output,
        'origin_map': {q: names[groups[q]] if q in groups else None for q in sorted(machine.states)},
        'implicit_sink': names[groups[None]] if None in groups else None,
        'unreachable': sorted(machine.states.difference(states)),
    }


def compare(left, right):
    alphabet = sorted(set(left.alphabet) | set(right.alphabet))
    start = (left.start, right.start)
    parents = {start: None}
    queue = deque([start])
    visited = 0
    while queue:
        pair = queue.popleft()
        visited += 1
        lstate, rstate = pair
        if (lstate in left.accept) != (rstate in right.accept):
            word = []
            while parents[pair] is not None:
                pair, token = parents[pair]
                word.append(token)
            word.reverse()
            return {'equivalent': False, 'witness': word, 'left': left.replay(word),
                    'right': right.replay(word), 'examined_pairs': visited}
        for token in alphabet:
            dest = (left.step(lstate, token), right.step(rstate, token))
            if dest not in parents:
                parents[dest] = (pair, token)
                queue.append(dest)
    return {'equivalent': True, 'witness': None, 'examined_pairs': visited}


def read_machine(path):
    value = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_object)
    if not isinstance(value, dict) or 'machine' not in value:
        return DFA(value)
    fields = {'machine', 'origin_map', 'unreachable', 'implicit_sink'}
    if set(value) != fields:
        raise ValueError('minimization report requires exactly machine, origin_map, unreachable, implicit_sink')
    machine = DFA(value['machine'])
    origin = value['origin_map']
    if not isinstance(origin, dict) or not origin:
        raise ValueError('report origin_map must be a nonempty object')
    targets = machine.states | {None}
    for source, dest in origin.items():
        if not source or (dest is not None and not isinstance(dest, str)) or dest not in targets:
            raise ValueError(f'invalid report origin_map entry {source!r}')
    unreachable = strings(value['unreachable'], 'report unreachable')
    if set(unreachable) != {source for source, dest in origin.items() if dest is None}:
        raise ValueError('report unreachable list disagrees with origin_map')
    sink = value['implicit_sink']
    if sink is not None and (not isinstance(sink, str) or sink not in machine.states):
        raise ValueError('invalid report implicit_sink')
    return machine


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('minimize', help='write a complete minimal machine and origin map').add_argument('machine')
    cmp = sub.add_parser('compare', help='return 1 on language difference or 0 on equivalence')
    cmp.add_argument('left')
    cmp.add_argument('right')
    run = sub.add_parser('run', help='accept or reject one JSON array of tokens with its state trace')
    run.add_argument('machine')
    run.add_argument('word', help='JSON token array, e.g. ["open", "close"]')
    args = parser.parse_args(argv)
    try:
        if args.action == 'compare':
            result = compare(read_machine(args.left), read_machine(args.right))
        elif args.action == 'minimize':
            result = minimize(read_machine(args.machine))
        else:
            word = strings(json.loads(args.word), 'word', unique=False)
            result = read_machine(args.machine).replay(word)
        print(json.dumps(result, indent=2))
        return int(args.action == 'compare' and not result['equivalent'])
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f'finiteglass: {error}\n')


if __name__ == '__main__':
    sys.exit(main())
