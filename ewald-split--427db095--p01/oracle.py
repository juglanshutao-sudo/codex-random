"""Unreduced eight-ion real/reciprocal sum, using nearest-neighbour units."""
import cmath
from fractions import Fraction
from itertools import product
from math import ceil, erfc, exp, fsum, pi, sqrt


def explicit_cell(b=1.3, real=6, reciprocal=6, length=2):
    rr, kk = Fraction(real)**2, Fraction(reciprocal)**2
    ions = [(p, (-1) ** sum(p)) for p in product(range(2), repeat=3)]
    images = range(-ceil((real + 1) / 2), ceil((real + 1) / 2) + 1)
    terms = []
    for pos, charge in ions:
        for other, other_charge in ions:
            for dx, dy, dz in product(images, repeat=3):
                x = pos[0] - other[0] + 2 * dx
                y = pos[1] - other[1] + 2 * dy
                z = pos[2] - other[2] + 2 * dz
                rsq = x*x + y*y + z*z
                if 0 < rsq <= rr:
                    r = sqrt(rsq)
                    terms.append(charge * other_charge * erfc(b*r) / r)
    modes = []
    indices = range(-int(reciprocal), int(reciprocal) + 1)
    for h in product(indices, repeat=3):
        n2 = sum(i*i for i in h)
        if 0 < n2 <= kk:
            phase = sum(q * cmath.exp(1j * pi * sum(i*x for i, x in zip(h, pos)))
                        for pos, q in ions)
            k2 = pi*pi*n2
            modes.append(2*pi/8 * abs(phase)**2 * exp(-k2/(4*b*b)) / k2)
    d = length / 2
    return (0.5*fsum(terms)/d, fsum(modes)/d, -8*b/(sqrt(pi)*d))


if __name__ == "__main__":
    real, reciprocal, self_energy = explicit_cell()
    madelung = -fsum([real, reciprocal, self_energy]) / 4
    error = abs(madelung - 1.7475645946331821906)
    print(f"L=2 b=1.3 R=6 K=6\nUreal={real:.17g} Uk={reciprocal:.17g} Uself={self_energy:.17g}")
    print(f"M={madelung:.17g} absolute_error={error:.5e} threshold=1e-10")
    assert error < 1e-10
