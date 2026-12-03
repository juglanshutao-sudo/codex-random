"""Exhaust the entire small parameter region against direct fraction enumeration."""
from math import gcd
from reconstruction import admissible, euclidean_probe


def run():
    total = found = missing = 0
    for m in range(2, 65):
        for a in range(0, 8):
            for b in range(1, 9):
                if 2 * a * b >= m:
                    continue
                answers = {}
                for d in range(1, b + 1):
                    if gcd(d, m) != 1:
                        continue
                    for n in range(-a, a + 1):
                        if gcd(n, d) == 1:
                            x = (n * pow(d, -1, m)) % m
                            assert x not in answers, (m, a, b, x)
                            answers[x] = (n, d)
                for x in range(m):
                    trace, facts = euclidean_probe(x, m, a, b)
                    actual = (facts["numerator"], facts["denominator"]) if admissible(facts) else None
                    assert actual == answers.get(x), (m, a, b, x, actual, answers.get(x))
                    found += actual is not None
                    missing += actual is None
                    total += 1
    print("Domain: 2 <= M <= 64, 0 <= A <= 7, 1 <= B <= 8, 2*A*B < M, every residue")
    print(f"{total} residue/bounds cases: {found} fractions, {missing} absent, zero discrepancies")


if __name__ == "__main__":
    run()
