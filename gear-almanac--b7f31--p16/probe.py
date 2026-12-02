"""Exhaust all canonical pairs for period <= 10 against day-by-day membership."""
from itertools import product
from math import lcm
from cycles import Alignment, Conflict, Rule, combine


def main():
    options = [(a, m) for m in range(1, 11) for a in range(m)]
    compatible = impossible = 0
    for (a, m), (b, n) in product(options, repeat=2):
        cycle = lcm(m, n)
        hits = [x for x in range(cycle) if (x-a) % m == (x-b) % n == 0]
        result = combine([Rule("A", a, m), Rule("B", b, n)])
        if hits:
            assert result == Alignment(hits[0], cycle)
            days = [x for x in range(-61, 37) if (x-a) % m == (x-b) % n == 0]
            observed = result.window(-61, 36)
            assert observed == (len(days), days[0] if days else None, days[-1] if days else None)
            compatible += 1
        else:
            assert isinstance(result, Conflict) and (b-a) % result.divisor
            impossible += 1
    print(f"canonical pairs={len(options)**2} compatible={compatible} impossible={impossible}")
    print("Checked complete period and signed inclusive window [-61, 36].")


if __name__ == "__main__":
    main()
