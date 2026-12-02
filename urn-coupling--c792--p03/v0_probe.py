"""Independent closed-form V0 oracle for fixtures with just one residual pair."""
import json
from fractions import Fraction
from pathlib import Path


def payoff_variance(weights, scores):
    probs = [Fraction(w, sum(weights)) for w in weights]
    mean = sum(w * s for w, s in zip(probs, scores))
    return sum(w * (s - mean) ** 2 for w, s in zip(probs, scores))


def probe(case):
    p, q, f = case['p'], case['q'], case['payoff']
    assert sum(p) == sum(q)
    surplus, = [i for i, w in enumerate(p) if w > q[i]]
    deficit, = [i for i, w in enumerate(q) if w > p[i]]
    change = Fraction(p[surplus] - q[surplus], sum(p))
    # Only the unmatched draw can change the payoff, so D is a scaled Bernoulli.
    vmax = change * (1 - change) * (f[surplus] - f[deficit]) ** 2
    vind = payoff_variance(p, f) + payoff_variance(q, f)
    return {'agreement': str(1 - change), 'independent_variance': str(vind),
            'maximal_variance': str(vmax), 'variance_ratio': str(vmax / vind)}


if __name__ == '__main__':
    cases = json.loads((Path(__file__).parent / 'examples/fixtures.json').read_text())
    print(json.dumps({c['name']: probe(c) for c in cases[:2]}, indent=2))
