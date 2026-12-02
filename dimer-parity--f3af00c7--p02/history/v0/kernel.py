"""V0 feasibility witness. Independent brute-force edge-order enumeration."""
from fractions import Fraction
from itertools import permutations
from math import factorial


def exhaustive(n):
    edges = tuple(range(max(0, n - 1)))
    count = 0
    for order in permutations(edges):
        free = set(range(n))
        for i in order:
            if i in free and i + 1 in free:
                free.remove(i)
                free.remove(i + 1)
        count += n - len(free)
    return Fraction(count, factorial(len(edges)))


def first_cut(n):
    u = [Fraction(0), Fraction(0)]
    for size in range(2, n + 1):
        u.append(2 + sum(u[i] + u[size - i - 2] for i in range(size - 1)) / (size - 1))
    return u[n]


if __name__ == '__main__':
    print('length,edge_orders,enumerated_sites,first_cut_sites')
    for n in range(9):
        measured, predicted = exhaustive(n), first_cut(n)
        print(n, factorial(max(0, n - 1)), measured, predicted, sep=',')
        assert measured == predicted
