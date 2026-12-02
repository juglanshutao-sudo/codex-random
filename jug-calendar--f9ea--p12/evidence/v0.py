"""Enumerate complete action sequences in a tiny fill-only labelled graph."""
from itertools import permutations
from math import factorial

def fill_order_oracle(size):
    finish = (1,) * size
    winners = set()
    for order in permutations(range(size)):
        state = [0] * size
        for step, jug in enumerate(order, 1):
            state[jug] = 1
            if tuple(state) == finish:
                assert step == size
                winners.add(order)
    return winners

if __name__ == "__main__":
    for size in (2, 3, 4, 5, 6):
        winners = fill_order_oracle(size)
        assert len(winners) == factorial(size)
        print(f"labelled unit jugs={size}, distance={size}, distinct shortest sequences={len(winners)}")
