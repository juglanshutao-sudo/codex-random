"""Recover the four published-system *seeds* with binary64 Newton grid search."""
from fractions import Fraction
from itertools import product
from make_inputs import published


def evaluate(poly, x, y, j=None):
    value = 0.
    for coeff, a, b in poly:
        powers = [a, b]
        coeff = float(Fraction(coeff))
        if j is not None:
            if not powers[j]:
                continue
            coeff *= powers[j]
            powers[j] -= 1
        value += coeff * x**powers[0] * y**powers[1]
    return value


def recover():
    equations = published()['equations']
    roots = set()
    for x, y in product([k/4 for k in range(-8,9)], repeat=2):
        try:
            for _ in range(40):
                f, g = [evaluate(p,x,y) for p in equations]
                (a,b), (c,d) = [[evaluate(p,x,y,j) for j in [0,1]] for p in equations]
                determinant = a*d-b*c
                dx, dy = (d*f-b*g)/determinant, (a*g-c*f)/determinant
                x, y = x-dx, y-dy
                if max(abs(dx),abs(dy)) < 1.e-10:
                    roots.add((round(x,7),round(y,7)))
                    break
        except (OverflowError,ZeroDivisionError):
            continue
    return sorted(roots)


if __name__ == '__main__':
    for x,y in recover():
        print(f'{x:.7f} {y:.7f}')
