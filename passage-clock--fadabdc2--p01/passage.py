"""Run the Passage Clock study and emit regenerable case and batch evidence."""
import argparse
import csv
import hashlib
import json
import math
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
from fractions import Fraction
from pathlib import Path
from random import Random
from statistics import NormalDist

from model import integer_thresholds, matrix_bvp, profiles, rational_bvp, transitions


def seed_for(seed, case, batch):
    key = json.dumps([seed, case, batch], separators=(",", ":"))
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")


FLOAT_DRAW_SPACING = Fraction(1, 2**53)


def plain_thresholds(down, up):
    """Preserve ordinary seeded draws; resolve sub-grid move or hold mass exactly."""
    move = down + up
    hold = 1 - move
    lower, upper = float(down), float(move)
    tiny = any(0 < mass < FLOAT_DRAW_SPACING for mass in (down, up, hold))
    collapsed = ((down > 0 and lower == 0.0) or
                 (up > 0 and lower == upper) or
                 (hold > 0 and upper == 1.0))
    if tiny or collapsed:
        return integer_thresholds(down, up)
    return None, lower, upper


def simulate(left, right, start, n, seed):
    width = len(left) + 1
    rates = [plain_thresholds(a, b) for a, b in zip(left, right)]
    rng = Random(seed)
    hits = total = squares = upper = upper_squares = 0
    for _ in range(n):
        position, steps = start, 0
        while 0 < position < width:
            denominator, down, move = rates[position - 1]
            draw = rng.random() if denominator is None else rng.randrange(denominator)
            if draw < down:
                position -= 1
            elif draw < move:
                position += 1
            steps += 1
        total += steps
        squares += steps * steps
        if position == width:
            hits += 1
            upper += steps
            upper_squares += steps * steps
    return dict(hits=hits, steps=total, steps_sq=squares,
                upper_steps=upper, upper_steps_sq=upper_squares)


def first_detection_budget(probability):
    """Smallest n with (1 - probability)**n <= 1/20, for exact rational input."""
    miss = 1 - probability
    if miss <= Fraction(1, 20):
        return 1
    # Bound log(20) / log(1/miss). Decimal.ln is correctly rounded to nearest;
    # expanding it by one representable value encloses the exact logarithm.
    # For n>1, no rational miss has miss**n == 1/20 (the exponent of 5 is 1).
    precision = 32
    while True:
        with localcontext() as ctx:
            ctx.prec = precision
            numerator, denominator = Decimal(miss.denominator), Decimal(miss.numerator)
            ctx.rounding = ROUND_FLOOR
            base_lo = numerator / denominator
            ctx.rounding = ROUND_CEILING
            base_hi = numerator / denominator
            if base_lo > 1:
                log_lo = ctx.ln(base_lo).next_minus()
                log_hi = ctx.ln(base_hi).next_plus()
                log_twenty = ctx.ln(Decimal(20))
                ctx.rounding = ROUND_FLOOR
                lo = log_twenty.next_minus() / log_hi
                ctx.rounding = ROUND_CEILING
                hi = log_twenty.next_plus() / log_lo
                low_n = lo.to_integral_value(rounding=ROUND_CEILING)
                high_n = hi.to_integral_value(rounding=ROUND_CEILING)
                if low_n == high_n:
                    return int(low_n)
        precision *= 2


def wilson(count, n):
    z = NormalDist().inv_cdf(0.975)
    center = (count + z*z/2) / (n + z*z)
    margin = z * math.sqrt(count*(1-count/n) + z*z/4) / (n+z*z)
    return max(0.0, center-margin), min(1.0, center+margin)


def standard_error(total, squares, n):
    if n < 2:
        return None
    return math.sqrt((n*squares-total*total)/(n*n*(n-1)))


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        table = csv.DictWriter(out, fieldnames=rows[0])
        table.writeheader()
        table.writerows(rows)


def study(config, output):
    n, repeats, seed = (config[key] for key in ("paths_per_batch", "batches", "seed"))
    if any(type(value) is not int or value < 1 for value in (n, repeats)):
        raise ValueError("paths_per_batch and batches must be positive integers")
    cases = config["cases"]
    if not cases or len({case["name"] for case in cases}) != len(cases):
        raise ValueError("supply nonempty cases with distinct names")
    summary, batches, states = [], [], []
    for case in cases:
        name, start = case["name"], case["start"]
        left, right = transitions(case)
        exact = profiles(left, right, rational_bvp)
        numeric = profiles(left, right, matrix_bvp)
        max_error = 0.0
        for i in range(1, case["width"]):
            row = dict(case=name, state=i)
            for label, reference, approx in zip(("u","t","upper_t"), exact, numeric):
                value = reference[i]
                row[f"{label}_fraction"] = str(value)
                row[f"{label}_float"] = approx[i]
                max_error = max(max_error, abs(approx[i]/float(value)-1))
            states.append(row)
        probability, mean_t, upper_t = [float(profile[start]) for profile in exact]
        for b in range(repeats):
            batch_seed = seed_for(seed, name, b)
            batches.append(dict(case=name, batch=b, seed=batch_seed, n=n,
                                **simulate(left, right, start, n, batch_seed)))
        rows = batches[-repeats:]
        totals = {key:sum(row[key] for row in rows) for key in
                  ("hits","steps","steps_sq","upper_steps","upper_steps_sq")}
        samples, hits = n*repeats, totals["hits"]
        zeros = sum(row["hits"] == 0 for row in rows)
        lo, hi = wilson(zeros, repeats)
        # Use the exact complement when a near-certain event rounds to 1.0.
        log_miss = (math.log1p(-probability) if probability <= 0.5
                    else math.log(float(1-exact[0][start])))
        predicted = math.exp(n*log_miss)
        n95 = first_detection_budget(exact[0][start])
        miss_consistent = abs(zeros-repeats*predicted) <= (
            1 + 4*math.sqrt(repeats*predicted*(1-predicted)))
        summary.append(dict(case=name, width=case["width"], start=start,
                            u=probability, mean_t=mean_t, upper_t=upper_t,
                            max_relative_error=max_error, paths=samples, hits=hits,
                            empirical_u=hits/samples,
                            zero_hit_upper95=(-math.expm1(math.log(0.05)/samples)
                                              if hits == 0 else None),
                            empirical_t=totals["steps"]/samples,
                            se_t=standard_error(totals["steps"], totals["steps_sq"], samples),
                            empirical_upper_t=totals["upper_steps"]/hits if hits else None,
                            se_upper_t=standard_error(totals["upper_steps"],
                                                      totals["upper_steps_sq"], hits),
                            batches=repeats, zero_batches=zeros, predicted_zero=predicted,
                            zero_ci_lo=lo, zero_ci_hi=hi, n95=n95,
                            stochastic_check=miss_consistent))
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in (("states",states),("batches",batches),("summary",summary)):
        write_table(output / f"{name}.csv", rows)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("study.json"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    try:
        rows = study(json.loads(args.config.read_text()), args.out)
    except (OSError, ValueError, KeyError, ArithmeticError) as exc:
        parser.exit(2, f"Experiment failed: {exc}\n")
    print("case              P(upper)    E[steps]  E[steps|upper]   hits   zero batches   n95")
    for row in rows:
        print(f"{row['case']:16s} {row['u']:9.3g} {row['mean_t']:11.3f} "
              f"{row['upper_t']:15.3f} {row['hits']:6d} "
              f"{row['zero_batches']:6d}/{row['batches']:<4d} {row['n95']:8d}")


if __name__ == "__main__":
    main()
