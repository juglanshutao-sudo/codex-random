"""V0: test stable routing of every slice element using its bit-prefix rank."""
from itertools import product
import json
import random


def verify(values, slices):
    dictionary = sorted(set(values))
    rows = [(dictionary.index(value), index) for index, value in enumerate(values)]
    checks = 0
    for shift in reversed(range((len(dictionary) - 1).bit_length())):
        bits = [(code >> shift) & 1 for code, _ in rows]
        next_rows = [item for bit, item in zip(bits, rows) if not bit]
        zeros = len(next_rows)
        next_rows.extend(item for bit, item in zip(bits, rows) if bit)
        prefix = [0]
        for bit in bits:
            prefix.append(prefix[-1] + bit)
        for left, right in slices:
            for bit in (0, 1):
                expected = [row for row in rows[left:right] if (row[0] >> shift) & 1 == bit]
                start, end = ((zeros + prefix[left], zeros + prefix[right]) if bit
                              else (left - prefix[left], right - prefix[right]))
                assert next_rows[start:end] == expected
                checks += 1
        rows = next_rows
    return checks


if __name__ == "__main__":
    checks = 0
    cases = 0
    for n in range(1, 7):
        slices = [(l, r) for l in range(n + 1) for r in range(l, n + 1)]
        for seq in product((-11, 0, 27), repeat=n):
            checks += verify(seq, slices)
            cases += 1
    rng = random.Random(731)
    seq = [rng.randrange(-18, 19) for _ in range(1025)]
    edges = [0, 7, 8, 63, 64, 511, 512, 513, 1024, 1025]
    checks += verify(seq, [(l, r) for l in edges for r in edges if l <= r])
    print(json.dumps(dict(seed=731, sequences=cases + 1, stable_route_checks=checks,
                          mismatch=0)))
