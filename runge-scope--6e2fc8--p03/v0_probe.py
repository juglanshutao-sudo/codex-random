"""Small exact-arithmetic feasibility experiment on the registered Runge case."""
from fractions import Fraction as F
from math import prod


def value(xs, ys, x, degree):
    if x in xs:
        return ys[xs.index(x)]
    terms = []
    for k, node in enumerate(xs):
        weight = sum(1 / prod(abs(node - xs[j]) for j in range(i, i + degree + 1) if j != k)
                     for i in range(max(0, k - degree), min(k, len(xs) - degree - 1) + 1))
        terms.append((-1) ** k * weight / (x - node))
    return sum(a*b for a,b in zip(terms, ys)) / sum(terms)


def runge(x):
    return 1 / (1 + 25*x*x)


if __name__ == '__main__':
    x = F(15, 16)
    for n in (9, 17):
        nodes = [F(2*i, n-1)-1 for i in range(n)]
        samples = [runge(t) for t in nodes]
        errors = [abs(value(nodes, samples, x, d)-runge(x)) for d in (3, n-1)]
        print(f'N={n} x={x} FH(3)={errors[0]} global={errors[1]}')
        assert errors[0] < errors[1]
