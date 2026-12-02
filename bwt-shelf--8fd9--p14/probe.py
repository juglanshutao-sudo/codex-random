#!/usr/bin/env python3
"""V0 gate: compare every suffix row and its LF predecessor on small inputs."""
from itertools import product
import json

from fmindex import FMIndex


def main():
    corpora = rows = worst = 0
    for length in range(9):
        for symbols in product(b"ab", repeat=length):
            data = bytes(symbols)
            index = FMIndex.build(data, k=3, s=4)
            oracle = sorted(range(length + 1), key=lambda i: data[i:])
            for row, offset in enumerate(oracle):
                assert index.offset(row) == offset
                assert oracle[index.lf(row)] == (offset - 1) % (length + 1)
                cursor, steps = row, 0
                while cursor not in index.samples:
                    cursor = index.lf(cursor)
                    steps += 1
                    assert steps < 4
                worst = max(worst, steps)
                rows += 1
            corpora += 1
    print(json.dumps(dict(binary_corpora=corpora, checked_suffix_rows=rows,
                          rank_stride=3, sample_stride=4, maximum_LF_steps=worst)))


if __name__ == "__main__":
    main()
