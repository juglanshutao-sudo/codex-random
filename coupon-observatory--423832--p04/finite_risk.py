"""Evaluate finite multinomial expectations without random draws. Writes CSV to stdout."""
import argparse
import csv
import math
import sys

from observatory import FAMILIES, METHODS, SIZES, population


def moments(probs, n, method):
    """Compute E[estimate - truth] and E[(estimate - truth)^2] for fixed n."""
    if not probs or n < 1 or method not in METHODS:
        raise ValueError('supply a finite population, positive sample size and known estimator')
    if any(not math.isfinite(p) or p <= 0 for p in probs) or not math.isclose(
            math.fsum(probs), 1, abs_tol=1e-14, rel_tol=0):
        raise ValueError('probabilities must be positive and sum to one')
    # Error per symbol is a_i when unobserved, b when observed exactly once.
    unseen = [(1 / len(probs) if method == 'uniform_model' else 0) - p for p in probs]
    single = 1 / n if method == 'singleton' else 0
    means, terms = [], []
    for i, p in enumerate(probs):
        a = unseen[i]
        p0 = (1 - p) ** n
        p1 = n * p * (1 - p) ** (n - 1)
        means.append(a * p0 + single * p1)
        terms.append(a * a * p0 + single * single * p1)
        cross_terms = []
        for j in range(i):
            q = probs[j]
            # Use fsum to preserve small tail mass, allowing exact two-symbol support.
            rest = max(0.0, math.fsum([1.0, -p, -q]))
            cross00 = a * unseen[j] * rest ** n
            cross01 = single * n * (a * q + unseen[j] * p) * rest ** (n - 1)
            cross11 = 0.0
            if n >= 2 and single:
                cross11 = single * single * n * (n - 1) * p * q * rest ** (n - 2)
            cross_terms.append(2 * (cross00 + cross01 + cross11))
        terms.append(math.fsum(cross_terms))
    return math.fsum(means), math.fsum(terms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--support', type=int, default=64)
    parser.add_argument('--sizes', nargs='+', type=int, default=SIZES)
    opts = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['family', 'support', 'n', 'method', 'expected_truth', 'bias', 'mse'])
    try:
        for family in FAMILIES:
            probs = population(family, opts.support)
            for n in opts.sizes:
                truth = math.fsum(p * (1 - p) ** n for p in probs)
                for method in METHODS:
                    bias, risk = moments(probs, n, method)
                    writer.writerow([family, opts.support, n, method, truth, bias, risk])
    except ValueError as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
