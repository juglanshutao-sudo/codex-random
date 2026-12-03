"""Enumerate every chain, cycle and boundary over Z/m for a tiny chain complex."""
from itertools import product


def enumerate_quotients(cells, boundaries, modulus):
    """Return (cycles, boundaries, homology) cardinalities by literal enumeration."""
    if type(modulus) is not int or not 2 <= modulus <= 65521:
        raise ValueError("coefficient ring modulus must be in 2..65521")
    if modulus**max(cells) > 50000:
        raise ValueError("coefficient ring enumeration allows at most 50000 vectors per chain group")
    maps = [[], *boundaries, [[] for _ in range(cells[-1])]]
    records = []
    for degree, size in enumerate(cells):
        def multiply(matrix, vector):
            return tuple(sum(a*b for a, b in zip(row, vector)) % modulus for row in matrix)
        chains = product(range(modulus), repeat=size)
        cycles = {v for v in chains if not any(multiply(maps[degree], v))}
        upper_size = cells[degree+1] if degree+1 < len(cells) else 0
        image = {multiply(maps[degree+1], v) for v in product(range(modulus), repeat=upper_size)}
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
