"""Enumerate every chain, cycle and boundary for a tiny finite-field complex."""
from itertools import product


def enumerate_quotients(cells, boundaries, p):
    maps = [[], *boundaries, [[] for _ in range(cells[-1])]]
    records = []
    for degree, size in enumerate(cells):
        def multiply(matrix, vector):
            return tuple(sum(a*b for a, b in zip(row, vector)) % p for row in matrix)
        chains = product(range(p), repeat=size)
        cycles = {v for v in chains if not any(multiply(maps[degree], v))}
        upper_size = cells[degree+1] if degree+1 < len(cells) else 0
        image = {multiply(maps[degree+1], v) for v in product(range(p), repeat=upper_size)}
        if not image.issubset(cycles):
            raise ValueError("boundary outside cycle group")
        records.append((len(cycles), len(image), len(cycles)//len(image)))
    return records


if __name__ == '__main__':
    import csv
    import sys
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['attachment_degree', 'p', 'degree', 'cycle_count', 'image_count', 'quotient_count'])
    for attachment in (1, 2, 4, 5):
        for p in (2, 3):
            sizes = enumerate_quotients([1, 1, 1], [[[0]], [[attachment]]], p)
            for degree, row in enumerate(sizes):
                expected = p if degree == 0 or attachment % p == 0 else 1
                assert row[-1] == expected
                out.writerow([attachment, p, degree, *row])
