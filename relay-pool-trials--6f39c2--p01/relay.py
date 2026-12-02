"""Finite-batch, two-stage testing of synthetic relay continuity flags."""
import argparse
import csv
import json
import math
import random
import statistics
import sys
from pathlib import Path
from fractions import Fraction


def check_model(rate, rho):
    if not 0 <= rate <= 1 or not 0 <= rho <= 1:
        raise ValueError("rate and rho must be finite numbers in [0, 1]")


def group_cost(size, rate, rho):
    if size == 1 or rate == 0:
        return 1.0
    if rate == 1:
        return 1.0 + size
    # log/expm1 preserves small positive-pool probabilities.
    log_clean = math.log1p(-rate) + (size - 1) * math.log1p(-rate * (1 - rho))
    return 1.0 - size * math.expm1(log_clean)


def expected(groups, rate, rho):
    return math.fsum(group_cost(size, rate, rho) for size in groups)


def plan_batch(count, cap, rate, rho):
    check_model(rate, rho)
    if count < 1 or cap < 1:
        raise ValueError("count and cap must be positive integers")
    limit = min(count, cap)
    # Binary inputs are dyadic rationals. Compare all costs in common integer
    # units, so even a crossing within one floating-point ulp is resolved.
    p, persistence = Fraction(rate), Fraction(rho)
    clean = 1 - p
    continuation = 1 - p * (1 - persistence)
    exact = [Fraction(0), Fraction(1)]
    for k in range(2, limit + 1):
        clean *= continuation
        exact.append(1 + k * (1 - clean))
    scale = math.lcm(*(c.denominator for c in exact))
    costs = [c.numerator * (scale // c.denominator) for c in exact]
    best = [0] * (count + 1)
    last = [0] * (count + 1)
    for m in range(1, count + 1):
        best[m], last[m] = min((best[m - k] + costs[k], k)
                               for k in range(1, min(m, limit) + 1))
    groups = []
    while count:
        k = last[count]
        groups.append(k)
        count -= k
    return groups[::-1]


def check_bits(bits):
    if not bits or set(bits) - {'0', '1'}:
        raise ValueError("provide one nonempty string of 0 and 1, without separators")


def inspect_batch(groups, bits, trace=False):
    check_bits(bits)
    if any(k < 1 for k in groups) or sum(groups) != len(bits):
        raise ValueError("group sizes must be positive and cover the batch exactly")
    defects = []
    group_tests = individual_tests = start = 0
    steps = []
    for size in groups:
        end = start + size
        if size == 1:
            individual_tests += 1
            group_outcome = None
            confirmed = True
        else:
            group_tests += 1
            group_outcome = '1' in bits[start:end]
            confirmed = group_outcome
            if confirmed:
                individual_tests += size
        if confirmed:
            defects.extend(i for i in range(start, end) if bits[i] == '1')
        if trace:
            steps.append(dict(start=start, stop=end, group_positive=group_outcome,
                              individually_tested=size if confirmed else 0))
        start = end
    result = dict(group_tests=group_tests, individual_tests=individual_tests,
                  calls=group_tests + individual_tests, defect_indices=defects)
    if trace:
        result['trace'] = steps
    return result


def sample_batch(count, rate, rho, rng):
    # A copy-or-redraw construction is independent of the cost calculation.
    bit = rng.random() < rate
    bits = [bit]
    for _ in range(count - 1):
        if rng.random() >= rho:
            bit = rng.random() < rate
        bits.append(bit)
    return ''.join('1' if v else '0' for v in bits)


def csv_file(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def experiment(directory, trials, seed):
    if trials < 2:
        raise ValueError("trials must be at least 2 for a paired standard error")
    directory.mkdir(parents=True, exist_ok=True)
    count, cap = 193, 32
    raw, cases, mismatch = [], [], []
    passed = high_conditions = failures = 0
    for pi, rate in enumerate((0.02, 0.05, 0.10)):
        for ri, rho in enumerate((0.0, 0.4, 0.75, 0.9)):
            case_seed = seed + 100 * pi + ri
            rng = random.Random(case_seed)
            aware = plan_batch(count, cap, rate, rho)
            iid = plan_batch(count, cap, rate, 0.0)
            a, b = expected(aware, rate, rho), expected(iid, rate, rho)
            if rho >= 0.75:
                high_conditions += 1
                passed += a <= 0.9 * b
            delta = []
            for trial in range(trials):
                bits = sample_batch(count, rate, rho, rng)
                truth = [i for i, bit in enumerate(bits) if bit == '1']
                first, second = inspect_batch(aware, bits), inspect_batch(iid, bits)
                mismatch_ids = int(first['defect_indices'] != truth or second['defect_indices'] != truth)
                failures += mismatch_ids
                delta.append(second['calls'] - first['calls'])
                raw.append(dict(rate=rate, rho=rho, seed=case_seed, trial=trial,
                                defects=len(truth), aware_calls=first['calls'],
                                iid_calls=second['calls'], direct_calls=count,
                                identity_error=mismatch_ids))
            cases.append(dict(rate=rate, rho=rho, aware_expected=round(a, 8),
                              iid_expected=round(b, 8), direct_calls=count,
                              relative_saving=round((b-a)/b, 8),
                              paired_mean_calls_saved=round(statistics.mean(delta), 8),
                              paired_se=round(statistics.stdev(delta)/math.sqrt(trials), 8),
                              trials=trials))
            for assumed in (0.0, 0.4, 0.75, 0.9):
                test_plan = plan_batch(count, cap, rate, assumed)
                c = expected(test_plan, rate, rho)
                mismatch.append(dict(rate=rate, true_rho=rho, assumed_rho=assumed,
                                     expected_calls=round(c, 8), excess_vs_oracle=round(c-a, 8)))
    summary = dict(batch_size=count, cap=cap, base_seed=seed, trials_per_condition=trials,
                   qualifying_conditions=passed, high_correlation_conditions=high_conditions,
                   required_conditions=5, required_saving=0.1, batches=len(raw),
                   identity_errors=failures, hypothesis_supported=passed >= 5 and failures == 0)
    csv_file(directory / 'paired_trials.csv', raw)
    csv_file(directory / 'conditions.csv', cases)
    csv_file(directory / 'mismatch.csv', mismatch)
    (directory / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    plan = cmds.add_parser('plan', help='plan a finite batch')
    plan.add_argument('--count', type=int, required=True)
    inspect = cmds.add_parser('inspect', help='replay a labelled batch; 1 means open circuit')
    source = inspect.add_mutually_exclusive_group(required=True)
    source.add_argument('--bits')
    source.add_argument('--file', type=Path, help='ASCII binary string with optional outer whitespace')
    for cmd in (plan, inspect):
        cmd.add_argument('--cap', type=int, default=32)
        cmd.add_argument('--rate', type=float, required=True)
        cmd.add_argument('--rho', type=float, required=True)
    bench = cmds.add_parser('experiment', help='run the registered condition grid')
    bench.add_argument('--out', type=Path, required=True)
    bench.add_argument('--trials', type=int, default=256)
    bench.add_argument('--seed', type=int, default=1951)
    args = parser.parse_args(argv)
    try:
        if args.command == 'experiment':
            result = experiment(args.out, args.trials, args.seed)
        else:
            if args.command == 'inspect':
                bits = args.file.read_text(encoding='ascii').strip() if args.file else args.bits
                check_bits(bits)
                count = len(bits)
            else:
                count = args.count
            groups = plan_batch(count, args.cap, args.rate, args.rho)
            result = dict(count=count, cap=args.cap, rate=args.rate, rho=args.rho,
                          groups=groups, expected_calls=expected(groups, args.rate, args.rho))
            if args.command == 'inspect':
                result.update(inspect_batch(groups, bits, trace=True))
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f'relay: {exc}\n')


if __name__ == '__main__':
    main(sys.argv[1:])
