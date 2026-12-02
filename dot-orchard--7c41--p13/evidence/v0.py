"""One-key experiment. Slots index writers A and B, clock is contiguous."""
from itertools import permutations


def join(left, right):
    a, births = left
    b, other = right
    live = births & other
    live |= {d for d in births if d[1] > b[d[0]]}
    live |= {d for d in other if d[1] > a[d[0]]}
    return tuple(map(max, zip(a, b))), live


def check():
    empty = ((0, 0), set())
    old = ((1, 0), {(0, 1)})
    removed = ((1, 0), set())
    new = ((1, 1), {(1, 1)})
    count = 0
    for order in set(permutations(('old', 'del', 'new', 'old'))):
        state = empty
        history = set()
        tombstones = set()
        for name in order:
            snap = {'old': old, 'del': removed, 'new': new}[name]
            state = join(state, snap)
            history |= {'old': {(0, 1)}, 'del': {(0, 1)}, 'new': {(0, 1), (1, 1)}}[name]
            tombstones |= {'old': set(), 'del': {(0, 1)}, 'new': {(0, 1)}}[name]
            assert state[1] == history - tombstones
            count += 1
        assert state == new
    print(f'PASS: 12 delivery orders including duplicates, {count} intermediate oracle matches')
    print('Stale A:1 stays retired; concurrent B:1 survives.')


if __name__ == '__main__':
    check()
