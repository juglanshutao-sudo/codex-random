"""Risk probe, V0. Explicit token moves are an independent oracle."""
from math import lcm


def move(row, cycle):
    out = row.copy()
    for source, target in zip(cycle, cycle[1:] + cycle[:1]):
        out[target - 1] = row[source - 1]
    return out


if __name__ == '__main__':
    row = list('ABCDE')
    a, b = [1, 2, 3], [3, 4]
    result = move(move(row, a), b)
    wrong_order = move(move(row, b), a)
    recovered = move(move(result, b[::-1]), a[::-1])
    print('A then B:', ''.join(result), '/ B then A:', ''.join(wrong_order))
    print('rewind:', ''.join(recovered))
    sizes = (3, 5, 7, 11, 13)
    print('39 positions, disjoint cycles:', sizes, 'period:', lcm(*sizes))
    assert result == list('CADBE') and wrong_order == list('DABCE') and recovered == row
