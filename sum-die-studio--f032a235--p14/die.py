"""Six-faced IID die, convolution and EM on totals (no third-party runtime)."""
import math
from collections import Counter

FACES = range(1, 7)
FAIR = (1 / 6,) * 6
MAX_ROLLS = 12
PRIOR_COUNT = 0.5
NEG_INF = float("-inf")


def logsum(values):
    values = [value for value in values if value != NEG_INF]
    if not values:
        return NEG_INF
    high = max(values)
    return high + math.log(sum(math.exp(value - high) for value in values))


def tables(probabilities, rolls, omit=None):
    """Log convolution coefficients by (number of rolls, sum)."""
    log_faces = [(j, math.log(p)) for j, p in zip(FACES, probabilities)
                 if p > 0 and j != omit]
    rows = [[0.0]]
    for n in range(1, rolls + 1):
        prev = rows[-1]
        current = [NEG_INF] * (6 * n + 1)
        for s in range(n, 6 * n + 1):
            current[s] = logsum(log_p + prev[s - j] for j, log_p in log_faces
                                if 0 <= s - j < len(prev))
        rows.append(current)
    return rows


def counts(probabilities, rows, n, s):
    prev = rows[n - 1]
    return [n * math.exp(math.log(p) + prev[s - j] - rows[n][s])
            if p and 0 <= s - j < len(prev) else 0.0
            for j, p in zip(FACES, probabilities)]


def update(probabilities, rows, frequencies, pseudo):
    expected = [pseudo] * 6
    for (n, s), freq in frequencies.items():
        for i, count in enumerate(counts(probabilities, rows, n, s)):
            expected[i] += count * freq
    norm = sum(expected)
    return tuple(x / norm for x in expected)


def objective(probabilities, rows, frequencies, pseudo):
    loglik = sum(freq * rows[n][s] for (n, s), freq in frequencies.items())
    return loglik + pseudo * sum(math.log(p) for p in probabilities) if pseudo else loglik


def optimize(start, frequencies, sample_size):
    nmax = max(n for n, _ in frequencies)
    p = start
    grid = tables(p, nmax)
    obj = objective(p, grid, frequencies, PRIOR_COUNT)
    initial = obj
    min_gain = math.inf
    for step in range(1, 601):
        p = update(p, grid, frequencies, PRIOR_COUNT)
        grid = tables(p, nmax)
        nxt = objective(p, grid, frequencies, PRIOR_COUNT)
        gain = (nxt - obj) / sample_size
        min_gain = min(min_gain, gain)
        obj = nxt
        if gain < -1e-10:
            raise ArithmeticError("EM penalized objective decreased")
        if gain < 1e-9:
            break
    return dict(p=p, initial_objective=initial, objective=obj, steps=step,
                converged=gain < 1e-9, min_gain_per_record=min_gain)


def fit(observations):
    freq = Counter((n, s) for _, n, s in observations)
    starts = (FAIR, (.30, .10, .10, .10, .10, .30), (.08, .32, .10, .10, .32, .08))
    runs = [optimize(start, freq, len(observations)) for start in starts]
    best = max(range(len(runs)), key=lambda i: runs[i]["objective"])
    support = [sum(f for (n, s), f in freq.items() if n - 1 <= s - j <= 6*(n-1))
               for j in FACES]
    return dict(p=runs[best]["p"], selected=best, runs=runs,
                compatible_records_per_face=support)


def explain(p, n, s):
    grid = tables(p, n)
    expected = counts(p, grid, n, s)
    marginals = []
    for j, prob in zip(FACES, p):
        excluded = tables(p, n, omit=j)
        marginal = []
        for k in range(n + 1):
            rest = s - k*j
            row = excluded[n - k]
            if 0 <= rest < len(row):
                mass = math.log(math.comb(n, k)) + k * math.log(prob) + row[rest]
                marginal.append(math.exp(mass - grid[n][s]))
            else:
                marginal.append(0.0)
        marginals.append(marginal)
    return dict(rolls=n, total=s, log_probability=grid[n][s],
                expected_counts=expected, count_probabilities=marginals)
