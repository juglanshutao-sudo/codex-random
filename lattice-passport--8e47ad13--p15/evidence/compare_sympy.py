"""Optional external reference replay. Requires SymPy 1.14.0."""
import random
import sys
from pathlib import Path

from sympy import Matrix, zeros
from sympy.matrices.normalforms import hermite_normal_form

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from passport import solve


def main():
    rng = random.Random(1508)
    for n in range(241):
        generators = [[rng.randint(-18, 18), rng.randint(-18, 18)] for _ in range(n % 9)]
        if n % 6 == 0:
            generators = [[k, -3*k] for k, _ in generators]
        source = Matrix(generators).T if generators else zeros(2, 0)
        reference = hermite_normal_form(source).T.tolist()
        candidate = solve({"generators": generators, "targets": []})["basis"]
        if candidate != reference:
            raise AssertionError((n, generators, reference, candidate))
    print("241 presentations matched SymPy.")


if __name__ == "__main__":
    main()
