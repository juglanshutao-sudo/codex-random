"""Compare fixed vs iid component membership under the post-review protocol."""
import csv
from fractions import Fraction
import gzip
import io
import math
from pathlib import Path
import random
import statistics

from bearings import estimate

SEEDS = range(32000, 33500)
CONDITIONS = [(n, p) for n in (12, 60, 180) for p in (Fraction(1, 2), Fraction(2, 3))]
CONDITIONS += [(60, Fraction(37, 60)), (60, Fraction(38, 60))]


def noiseless_report(n, zeros):
    return 4 * abs(2 * zeros - n) >= n


def exact_probability(n, p, model):
    if model == 'fixed':
        return Fraction(int(noiseless_report(n, int(n * p))))
    return sum((math.comb(n, k) * p**k * (1 - p)**(n - k) for k in range(n + 1)
                if noiseless_report(n, k)), Fraction(0))


def wilson(successes, n):
    z = statistics.NormalDist().inv_cdf(.975)
    q = successes / n
    scale = 1 + z**2 / n
    center = (q + z**2 / (2*n)) / scale
    half = z * math.sqrt(q * (1-q) / n + z**2 / (4*n*n)) / scale
    return (0 if successes == 0 else center-half, 1 if successes == n else center+half)


def median_interval(values):
    """Invert fair-binomial sign tails for a conservative 95% median interval."""
    ordered = sorted(values)
    n = len(ordered)
    if not n:
        return None, None
    total, term, lower_tail, rank = 2**n, 1, 0, 0
    for k in range(n//2 + 1):
        lower_tail += term
        if lower_tail * 40 > total:
            break
        rank = k + 1
        term = term * (n - k) // (k + 1)
    return (ordered[rank-1], ordered[n-rank]) if rank else (0, 180)


def batches(n, p, model, sigma):
    fixed_count = int(n * p)
    probability = float(p)
    for seed in SEEDS:
        member, noise = random.Random(seed), random.Random(seed + 1_000_000)
        choices = ([i < fixed_count for i in range(n)] if model == 'fixed'
                   else [member.random() < probability for _ in range(n)])
        headings = [(0 if zero else 180) + noise.gauss(0, sigma) for zero in choices]
        target = None if p == Fraction(1, 2) else 0
        result = estimate(headings, 'deg', target=target)
        reported = int(result['decision'] == 'reported')
        zeros = sum(choices)
        if sigma == 0 and bool(reported) != noiseless_report(n, zeros):
            raise ArithmeticError(f'Analytic decision mismatch at n={n}, k={zeros}, seed={seed}')
        yield {'seed': seed, 'zero_count': zeros, 'R': result['R'], 'reported': reported,
               'circular_error_deg': result['circular_error_deg'], 'reported_error_deg': result['reported_error_deg']}


def summarize(group):
    reported = sum(r['reported'] for r in group)
    n = len(group)
    low, high = wilson(reported, n)
    circular = [r['circular_error_deg'] for r in group if r['circular_error_deg'] is not None]
    selective = [r['reported_error_deg'] for r in group if r['reported_error_deg'] is not None]
    ml, mh = median_interval(selective)
    return {'batches': n, 'reported': reported, 'report_fraction': reported/n, 'abstention': 1-reported/n,
            'report_wilson_low': low, 'report_wilson_high': high, 'circular_scored': len(circular),
            'median_circular_error_deg': statistics.median(circular) if circular else None,
            'reported_scored': len(selective), 'median_reported_error_deg': statistics.median(selective) if selective else None,
            'reported_median_low_deg': ml, 'reported_median_high_deg': mh}


def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    summaries = []
    path = out / 'membership_trials.csv.gz'
    with path.open('wb') as binary, gzip.GzipFile(filename='', mode='wb', fileobj=binary, mtime=0) as zipped, \
            io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
        writer = None
        for n, p in CONDITIONS:
            for model in ('fixed', 'iid'):
                for sigma in (0, 5):
                    info = {'n': n, 'p_zero': str(p), 'model': model, 'sigma_deg': sigma}
                    group = list(batches(n, p, model, sigma))
                    if writer is None:
                        writer = csv.DictWriter(stream, fieldnames=list(info) + list(group[0]), lineterminator='\n')
                        writer.writeheader()
                    writer.writerows({**info, **row} for row in group)
                    exact = exact_probability(n, p, model) if sigma == 0 else None
                    expected_length = abs(2*float(p)-1) * math.exp(-math.radians(sigma)**2/2)
                    summaries.append({**info, **summarize(group), 'length_of_expected_vector': expected_length,
                                      'exact_noiseless_report_fraction': str(exact) if exact is not None else None,
                                      'exact_noiseless_report_probability': float(exact) if exact is not None else None})
    with (out / 'membership_summary.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(summaries)
    return {'cells': len(summaries), 'batches_per_cell': len(SEEDS), 'trials': len(summaries) * len(SEEDS)}
