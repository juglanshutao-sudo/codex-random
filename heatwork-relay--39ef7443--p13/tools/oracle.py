"""Independent tuple-state graph. Each occupied cell contains (order_index, dose)."""
from functools import cache
from itertools import chain


def initial(rules):
    return (0, tuple((i, 0) for i in range(3)), 3, 0)


def moves(rules, state):
    beat, racks, waiting, paid = state
    beat += 1
    for k in range(2):
        swapped = list(racks)
        swapped[k], swapped[k + 1] = swapped[k + 1], swapped[k]
        fired = [None if x is None else (x[0], x[1] + 3 - i) for i, x in enumerate(swapped)]
        if any(x and x[1] > rules[x[0]][1] for x in fired):
            continue
        ready = (i for i, x in enumerate(fired) if x and x[1] >= rules[x[0]][0])
        for slot in chain([None], ready):
            after = fired.copy()
            ledger = paid
            received = None
            if slot is not None:
                received = after[slot][0]
                ledger |= 1 << received
                after[slot] = None
            if any(not ledger & (1 << i) and rule[2] <= beat for i, rule in enumerate(rules)):
                continue
            front = waiting
            for i, cell in enumerate(after):
                if cell is None and front < len(rules):
                    after[i] = (front, 0)
                    front += 1
            yield (k, received), (beat, tuple(after), front, ledger)


def analyze(rules):
    full = (1 << len(rules)) - 1
    @cache
    def shortest(state):
        if state[-1] == full:
            return ()
        options = [(a,) + p for a, s in moves(rules, state) if (p := shortest(s)) is not None]
        return min(options, key=len, default=None)
    return shortest
