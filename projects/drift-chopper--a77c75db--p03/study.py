"""Reproducible fixed-budget experiment and window-matched sensitivity analysis."""
import csv
import json
import math
import random
import statistics
from pathlib import Path

from drift import ABAB, ABBA, certificate, dot

SEED, N = 4107, 10_000
VOLTAGE, OFFSET = 10.0, 12.0
REGULAR = (0, 1, 2, 3)
DELAYED = (0, 1, 2, 4)
METHODS = (("two_AB", ABAB, False), ("ABBA", ABBA, False),
           ("ABBA_clock", ABBA, True))
# Each scenario's two sequencing options use identical clock times and read budget.
CONDITIONS = (
    ("equal_linear_exact", REGULAR, 1, 0, 0),
    ("late_linear_exact", DELAYED, 1, 0, 0),
    ("equal_curve_exact", REGULAR, 0, 1, 0),
    ("late_curve_exact", DELAYED, 0, 1, 0),
    ("equal_noise", REGULAR, 0, 0, 1),
    ("late_noise", DELAYED, 0, 0, 1),
    ("late_linear_noise", DELAYED, 1, 0, 1),
    ("window_matched_linear_noise", (0, 0.5, 1.5, 3), 1, 0, 1),
    ("window_matched_curve_noise", (0, 0.5, 1.5, 3), 0, 1, 1),
)


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evaluate(condition, bank):
    label, times, a, q, sigma = condition
    rows, samples = [], []
    for name, signs, adjust in METHODS:
        cert = certificate(times, signs, adjust)
        means = [s*VOLTAGE + OFFSET + a*t + q*t*t for s, t in zip(signs, times)]
        bias = a*cert.linear + q*cert.quadratic
        var = sigma*sigma*cert.noise_factor
        observed = []
        for i, noise in enumerate(bank if sigma else bank[:1]):
            readings = [mu + sigma*z for mu, z in zip(means, noise)]
            estimate = cert.estimate(readings)
            observed.append(estimate)
            if i < 3:
                for j, reading in enumerate(readings):
                    samples.append(dict(condition=label, method=name, replicate=i+1,
                                        point=j+1, time_s=times[j], sign=signs[j],
                                        reading_uv=reading, weight=cert.weights[j],
                                        contribution_uv=cert.weights[j]*reading))
        empirical_mean = statistics.fmean(observed)
        empirical_var = statistics.variance(observed) if sigma else 0.0
        empirical_mse = statistics.fmean((v-VOLTAGE)**2 for v in observed)
        n = len(observed)
        mean_tol = 4*math.sqrt(var/n) if sigma else 1e-9
        var_tol = 4*var*math.sqrt(2/(n-1)) if sigma else 1e-9
        mean_ok = abs(empirical_mean - (VOLTAGE + bias)) <= mean_tol
        var_ok = abs(empirical_var - var) <= var_tol
        rows.append(dict(condition=label, method=name, n=n, times_s="|".join(map(str, times)),
                         span_s=times[-1]-times[0], slope_uv_s=a, quadratic_uv_s2=q,
                         noise_sd_uv=sigma, theory_bias_uv=bias, sample_bias_uv=empirical_mean-VOLTAGE,
                         theory_var_uv2=var, sample_var_uv2=empirical_var,
                         theory_mse_uv2=var+bias*bias, sample_mse_uv2=empirical_mse,
                         mean_tolerance_uv=mean_tol, variance_tolerance_uv2=var_tol,
                         mean_pass=mean_ok, variance_pass=var_ok))
    return rows, samples


def window_sweep():
    # Keep endpoints fixed; move the two interior readings toward the start together.
    rows = []
    for step in range(19):
        shift = step/20
        times = (0, 1-shift, 2-shift, 3)
        equal = certificate(times, ABBA, False)
        clock = certificate(times, ABBA, True)
        if abs(equal.linear) > 1e-12:
            crossing = math.sqrt(max(0.0, clock.noise_factor - equal.noise_factor))/abs(equal.linear)
        else:
            crossing = None
        rows.append(dict(shift_s=shift, span_s=3, middle1_s=times[1], middle2_s=times[2],
                         equal_linear_s=equal.linear, clock_linear_s=clock.linear,
                         equal_quadratic_s2=equal.quadratic, clock_quadratic_s2=clock.quadratic,
                         equal_var_factor=equal.noise_factor, clock_var_factor=clock.noise_factor,
                         crossover_slope_at_sigma1_uv_s=crossing))
    return rows


def run(out):
    from plot_results import render
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    bank = [[rng.gauss(0, 1) for _ in range(4)] for _ in range(N)]
    results, samples = [], []
    for condition in CONDITIONS:
        rows, example = evaluate(condition, bank)
        results.extend(rows)
        samples.extend(example)
    sweep = window_sweep()
    save_csv(out/"conditions.csv", results)
    save_csv(out/"readings.csv", samples)
    save_csv(out/"timing-sweep.csv", sweep)
    # The exact Gaussian elimination oracle and unit tests independently check the formulas.
    passed = [r for r in results if r["mean_pass"] and r["variance_pass"]]
    summary = dict(seed=SEED, stochastic_repeats=N, independent_readings_per_cycle=4,
                   conditions=len(CONDITIONS), method_condition_rows=len(results),
                   accepted_rows=len(passed), generating_voltage_uv=VOLTAGE, offset_uv=OFFSET,
                   noise_distribution="independent standard Gaussian per reading; paired across methods",
                   reading_excerpt="all four readings of first three trials (one for noiseless rows)")
    content = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    (out/"summary.json").write_text(content, encoding="utf-8")
    render(sweep, out/"timing-sweep.svg")
    print(content, end="")
    return len(passed) == len(results)
