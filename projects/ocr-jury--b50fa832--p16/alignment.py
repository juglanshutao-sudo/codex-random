"""Unit-cost global edit alignment of Python code points; the empty string is a gap."""
from itertools import zip_longest

GAP = ""


def align(left, right):
    matrix = [list(range(len(right) + 1))]
    for i, a in enumerate(left, 1):
        row = [i]
        prev = matrix[-1]
        for j, b in enumerate(right, 1):
            row.append(min(prev[j - 1] + (a != b), prev[j] + 1, row[-1] + 1))
        matrix.append(row)
    i, j = len(left), len(right)
    pairs = []
    while i or j:
        if i and j and matrix[i][j] == matrix[i - 1][j - 1] + (left[i - 1] != right[j - 1]):
            i -= 1
            j -= 1
            pair = left[i], right[j]
        elif i and matrix[i][j] == matrix[i - 1][j] + 1:
            i -= 1
            pair = left[i], GAP
        else:
            j -= 1
            pair = GAP, right[j]
        pairs.append(pair)
    return pairs[::-1]


def distance(a, b):
    return sum(x != y for x, y in align(a, b))


def project(pivot, other):
    """Store material inserted before each pivot character and at the trailing edge."""
    slots = [[] for _ in range(len(pivot) + 1)]
    matches = []
    for a, b in align(pivot, other):
        if a:
            matches.append(b)
        else:
            slots[len(matches)].append(b)
    return slots, matches


def columns(strings):
    """Star alignment anchored at the first source. Realign two-way insertion runs."""
    pivot = strings[0]
    projected = [project(pivot, s) for s in strings[1:]]
    for i in range(len(pivot) + 1):
        runs = [s[i] for s, _ in projected]
        if any(runs):
            if len(runs) == 2:
                inserted = align(*runs)
            else:
                inserted = zip_longest(*runs, fillvalue=GAP)
            for values in inserted:
                yield (GAP, *values)
        if i < len(pivot):
            yield (pivot[i], *(m[i] for _, m in projected))
