"""Optional differential run against SymPy; the delivered CLI has no dependency."""
import random
import sympy
from sympy.ntheory.modular import solve_congruence
from cycles import Alignment, Conflict, Rule, combine


def main():
    rng = random.Random(1616)
    agree = conflict = 0
    for i in range(800):
        anchor = rng.randint(-10**80, 10**80)
        moduli = [rng.randint(2, 10**9) for _ in range(rng.randint(2, 12))]
        residues = [anchor if i % 2 else rng.randint(-10**80, 10**80) for _ in moduli]
        pairs = list(zip(residues, moduli))
        baseline = solve_congruence(*pairs, check=False)
        result = combine([Rule(str(j), a, m) for j, (a, m) in enumerate(pairs)])
        if baseline is None:
            assert isinstance(result, Conflict)
            conflict += 1
        else:
            assert result == Alignment(*map(int, baseline))
            agree += 1
    print(f"SymPy {sympy.__version__}, solve_congruence(check=False), seed=1616")
    print(f"cases=800 compatible={agree} impossible={conflict} disagreements=0")


if __name__ == "__main__":
    main()
