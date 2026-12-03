"""Independent one-riffle oracle: Bernoulli word specifies packet sizes and drops."""
import csv
from collections import Counter
from itertools import permutations, product
from math import comb
from pathlib import Path


def physical_counts(n):
    counts = Counter()
    for word in product(range(2), repeat=n):
        split = word.count(0)
        packets = (iter(range(split)), iter(range(split, n)))
        order = tuple(next(packets[side]) for side in word)
        counts[order] += 1
    return counts


def main():
    path = Path(__file__).parent / "evidence/v0-physical.tsv"
    with path.open("w") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["n", "order_0based", "word_count", "formula_count", "denominator"])
        for n in range(1, 7):
            observed = physical_counts(n)
            assert sum(observed.values()) == 2**n
            for order in permutations(range(n)):
                d = sum(order.index(i) > order.index(i+1) for i in range(n-1))
                weight = comb(2+n-1-d, n)
                assert observed[order] == weight
                writer.writerow([n, "".join(map(str, order)), observed[order], weight, 2**n])
    print("Verified each of 873 labelled orders across n=1..6 against all physical drop words.")


if __name__ == "__main__":
    main()
