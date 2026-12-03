"""Small-state experiment, independent of the production codec.

Instead of a threshold for emission, enumerate the normalized outputs for
each symbol. Encode by directly looking up the inverse of this table.
"""
from itertools import product

LOW, BASE, TOTAL = 4, 4, 4
rows = {}
for state in range(LOW, LOW * BASE):
    group, slot = divmod(state, TOTAL)
    symbol, previous = ("B", group) if slot == 3 else ("A", group * 3 + slot)
    rows[symbol, previous] = state

def trip(message):
    state, spilled, states = LOW, [], []
    for symbol in reversed(message):
        while (symbol, state) not in rows:
            state, digit = divmod(state, BASE)
            spilled.append(digit)
        state = rows[symbol, state]
        states.append(state)
    final, wire = state, spilled[::-1]
    recovered, cursor = "", 0
    while len(recovered) < len(message):
        (symbol, state), = [key for key, result in rows.items() if result == state]
        recovered += symbol
        while state < LOW:
            state = state * BASE + wire[cursor]
            cursor += 1
    assert (recovered, state, cursor) == (message, LOW, len(wire))
    return states, final, wire

if __name__ == "__main__":
    for length in range(9):
        for symbols in product("AB", repeat=length):
            trip("".join(symbols))
    print("L=4, radix=4, M=4; A covers slots 0..2, B covers slot 3")
    print("ABABB: push states, final state, digits in read order =", trip("ABABB"))
    print("511 strings (lengths 0..8) recovered, seed reached, wire exhausted")
