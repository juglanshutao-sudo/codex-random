"""V0: search for a finite, distinct-boundary counterexample on labeled triples."""
from fractions import Fraction
from itertools import permutations, product


def sorted_seats(pop, extra):
    return sorted(
        ((Fraction(p*p, (k-1)*k), -i, k)
         for i, p in enumerate(pop) for k in range(2, extra+3)),
        reverse=True,
    )


def brute(pop, extra, routes):
    initial = sorted_seats(pop, extra)[:extra]
    for t in range(1, max(pop)):
        for donor, recipient in routes:
            if t >= pop[donor]:
                continue
            edited = list(pop)
            edited[donor] -= t
            edited[recipient] += t
            changed = sorted_seats(edited, extra)[:extra]
            if sorted(i for _, i, _ in changed) != sorted(i for _, i, _ in initial):
                return t, donor, recipient


if __name__ == "__main__":
    for pop in product(range(2, 19), repeat=3):
        for extra in range(1, 7):
            ranked = sorted_seats(pop, extra)
            d, r = -ranked[extra-1][1], -ranked[extra][1]
            if d == r:
                continue
            adjacent = brute(pop, extra, [(d, r)])
            any_pair = brute(pop, extra, list(permutations(range(3), 2)))
            if adjacent and any_pair and any_pair[0] < adjacent[0]:
                print(dict(pop=pop, house=extra+3, adjacent=adjacent, optimal=any_pair))
                raise SystemExit
