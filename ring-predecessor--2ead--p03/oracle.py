"""Independent reference using Wolfram's 111,110,...,000 rule-table order."""
from collections import Counter
from itertools import product


def replay(rule, state):
    table = dict(zip(("111", "110", "101", "100", "011", "010", "001", "000"),
                     format(rule, "08b")))
    left = state[-1] + state[:-1]
    right = state[1:] + state[:1]
    return "".join(table[a+b+c] for a, b, c in zip(left, state, right))


def states(n):
    for bits in product("01", repeat=n):
        yield "".join(bits)


def forward_histogram(rule, n):
    return Counter(replay(rule, state) for state in states(n))


def unrestricted_histogram(rule, n):
    """All n+2-bit strings, with free and distinct boundary cells."""
    outputs = format(rule, "08b")[::-1]
    counts = Counter()
    for row in states(n+2):
        observed = "".join(outputs[int(row[i:i+3], 2)] for i in range(n))
        counts[observed] += 1
    return counts
