"""Construct an exactly invisible C5 peak and verify its area with fractions."""
from fractions import Fraction
from math import comb
import json


def example():
    center, width = Fraction(1, 8), Fraction(1, 64)
    nodes = [Fraction(i, 4) for i in range(5)]
    mass = 2 * sum(Fraction((-1)**k * comb(6, k), 2*k+1) for k in range(7))
    def sample(x):
        u = (x-center)/width
        return (1-u*u)**6/(width*mass) if abs(u)<1 else Fraction(0)
    samples = [sample(x) for x in nodes]
    assert all(value == 0 for value in samples)
    assert 0 <= center-width < center+width <= 1
    return dict(center=str(center), width=str(width),
                support=[str(center-width), str(center+width)],
                nodes=list(map(str, nodes)), sample_values=list(map(str, samples)),
                embedded_estimates=[0, 0], unnormalized_integral=str(width*mass),
                normalization=str(1/(width*mass)), exact_normalized_mass=1)


if __name__ == '__main__':
    print(json.dumps(example(), indent=2))
