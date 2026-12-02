"""Three-site, one-step reference calculation with exact rational weights."""
from fractions import Fraction as F
from itertools import product


def run():
    configs = list(product((-1, 1), repeat=3))
    energy = lambda s: -sum(a*b for a, b in zip(s, s[1:] + s[:1]))
    energies = [energy(s) for s in configs]
    assert sorted(energies) == [-3]*2 + [1]*6
    # beta J = log(2), so the unnormalized weights are rational.
    weights = [F(2)**(-e) for e in energies]
    mean = sum(w*e for w, e in zip(weights, energies))/sum(weights)/3
    print(f"L=3; energies={energies}; equilibrium E/(JL)={mean}")
    for kernel, probability in (("metropolis", F(1,16)), ("heatbath", F(1,17))):
        row = [F(0)]*8
        source = configs[-1]
        for i in range(3):
            changed = list(source)
            changed[i] *= -1
            row[configs.index(tuple(changed))] += probability/3
            row[-1] += (1-probability)/3
        assert sum(row) == 1 and sum(x > 0 for x in row) == 4
        print(f"{kernel} from +++: {[str(p) for p in row]}; mass={sum(row)}")


if __name__ == "__main__":
    run()
