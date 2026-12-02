"""Frozen matched Monte Carlo design and report generator."""
import csv
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from ratio import BOUNDED, NAMES, Z95, delta, fieller

SEED = 20261201
N = 8192


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def median(values):
    return float(np.median(values)) if len(values) else None


def trial(d, truth, corr, draws):
    u, v = draws.T
    x = d + u
    y = truth*d + corr*u + math.sqrt(1-corr*corr)*v
    sets = fieller(x, y, corr=corr)
    low, high = delta(x, y, corr=corr)
    fieller_hit = sets.contains(truth)
    delta_hit = (low <= truth) & (truth <= high)
    bounded = sets.kind == BOUNDED
    # Direct contrast test independent of the quadratic roots / topology.
    score_hit = np.abs(y-truth*x) <= Z95 * math.sqrt(1 + truth**2 - 2*corr*truth)
    f, b = fieller_hit.mean(), delta_hit.mean()
    diff = fieller_hit.astype(int) - delta_hit.astype(int)
    codes = sets.kind.astype('uint8') | (fieller_hit.astype('uint8') << 3) | (delta_hit.astype('uint8') << 4)
    widths = high-low
    return dict(
        d=d, ratio=truth, corr=corr, trials=len(draws),
        fieller_coverage=f, delta_coverage=b,
        fieller_mcse=math.sqrt(f*(1-f)/len(draws)), delta_mcse=math.sqrt(b*(1-b)/len(draws)),
        paired_difference=diff.mean(), paired_mcse=diff.std(ddof=1)/math.sqrt(len(draws)),
        **{name:int((sets.kind == i).sum()) for i, name in enumerate(NAMES)},
        bounded_theory=NormalDist().cdf(-Z95-d) + NormalDist().cdf(d-Z95),
        fieller_width_on_bounded=median((sets.upper-sets.lower)[bounded]),
        delta_width_on_bounded=median(widths[bounded]), delta_width_all_finite=median(widths[np.isfinite(widths)]),
        undefined_delta=int(np.isnan(low).sum()), oracle_disagreements=int((score_hit != fieller_hit).sum())
    ), codes


def render_report(rows):
    weak = [r for r in rows if r['d'] == .25]
    strong = [r for r in rows if r['d'] == 8]
    worst = max(abs(r['fieller_coverage']-.95) for r in rows)
    mismatches = sum(r['oracle_disagreements'] for r in rows)
    weak_unbounded = min(1-r['bounded']/N for r in weak)
    strong_unbounded = max(1-r['bounded']/N for r in strong)
    low = min(weak, key=lambda r:r['delta_coverage'])
    high = max(weak, key=lambda r:r['delta_coverage'])
    difference = max(abs(r['paired_difference']) for r in strong)
    def verdict(test):
        return 'Supported on this grid' if test else 'Refuted on this grid'
    lines = [
        '# Ratio Compass · simulation results', '',
        f'The {len(rows)} matched cells each use {N:,} draws (seed {SEED}). Each nominal set has 95% confidence. Sampling uncertainty is Monte Carlo error under this model.', '',
        '| Frozen claim | Result | Evidence |', '|---|---|---|',
        f'| H1 · Fieller within 0.012 of nominal and direct inversion agrees | {verdict(worst <= .012 and mismatches == 0)} | Maximum departure {worst:.4f}. {mismatches} membership disagreements. |',
        f'| H2 · Unbounded on ≥90% of weak and ≤1% of strong cases | {verdict(weak_unbounded >= .9 and strong_unbounded <= .01)} | Weak minimum {weak_unbounded:.2%}. Strong maximum {strong_unbounded:.2%}. |',
        f"| H3 · Weak delta coverage below 90% and above 97% | {verdict(low['delta_coverage'] < .9 and high['delta_coverage'] > .97)} | Minimum {low['delta_coverage']:.2%} at ratio {low['ratio']}, correlation {low['corr']}. Maximum {high['delta_coverage']:.2%} at ratio {high['ratio']}, correlation {high['corr']}. |",
        f'| H4 · Strong absolute paired coverage difference ≤0.025 | {verdict(difference <= .025)} | Maximum {difference:.4f}. |', '',
        '## When the denominator separates from zero', '',
        'A bounded result occurs exactly when the observed denominator lies outside ±z standard errors. The same denominator draws occur in all nine cells for a given signal. The remaining topology frequencies depend on the numerator and correlation.', '',
        '| Denominator signal | Observed bounded | Analytic probability |', '|---:|---:|---:|'
    ]
    for r in rows[::9]:
        lines.append(f"| {r['d']} | {r['bounded']/N:.4f} | {r['bounded_theory']:.4f} |")
    lines += ['', '## Every matched cell', '',
              'MCSEΔ is the standard error of the paired Fieller-minus-delta coverage difference. Both width columns are medians on the bounded Fieller subset. See summary.csv for unconditional finite delta widths, both marginal MCSEs and all topology counts.', '',
              '| d | Ratio | Corr. | Fieller | Delta | MCSEΔ | Bounded n | Two rays n | All ℝ n | Width F | Width Δ |',
              '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        lines.append('| {d} | {ratio} | {corr} | {fieller_coverage:.4f} | {delta_coverage:.4f} | {paired_mcse:.4f} | {bounded} | {disconnected} | {all} | {fieller_width_on_bounded:.3f} | {delta_width_on_bounded:.3f} |'.format(**r))
    lines += ['', 'The Gaussian contrast at the true ratio has mean zero and known variance, giving exact 95% coverage in the model. Finite simulation percentages fluctuate about this target. A whole-line answer supplies no slope exclusion. Two rays exclude a middle band and retain arbitrarily large positive and negative ratios. Comparing widths only within finite answers selects on denominator significance, especially strongly at d=0.25.', '',
              'The same random draws connect all rows. The study covers prespecified mean estimates, positive-definite known sampling covariance and nonzero population denominators. Changing the sampling model or estimating covariance requires a new calibration.', '']
    return '\n'.join(lines)


def run(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    draws = np.random.Generator(np.random.PCG64(SEED)).standard_normal((N, 2))
    rows, codes = [], []
    for d in (.25, 2, 8):
        for truth in (0, 1, 4):
            for corr in (-.8, 0, .8):
                row, code = trial(d, truth, corr, draws)
                rows.append(row)
                codes.append(code)
    np.savez_compressed(output/'raw.npz', draws=draws, outcomes=np.asarray(codes))
    write_csv(output/'summary.csv', rows)
    (output/'report.md').write_text(render_report(rows))
    return rows
