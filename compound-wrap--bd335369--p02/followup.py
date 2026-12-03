"""Post-V1 tilt budget and high-precision forensic experiments, standard library only."""
import argparse
import math
from decimal import Decimal as D, localcontext
from pathlib import Path

from compound import CASES, audit
from run import write_csv, write_json

TILTS = (0, 2, 5, 10, 15, 20, 25, 30, 35, 40)
HOLDOUT = {"steps-2-5-11": {2:.25, 5:.5, 11:.25}, "steps-0-17": {0:.5, 17:.5}}
PI = D("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117067982148086513282306647")


def choose_tilt(rate, mass, length, keep, tolerance):
    # S >= L requires N >= m. This Chernoff bound does not use the reference coefficients.
    m = math.ceil(length / max(mass))
    log_tail = -rate + m*(1+math.log(rate/m)) if m > rate else 0.0
    for t in TILTS:
        alias = math.exp(log_tail-t)
        empirical = 8 * 2**-52 * math.exp(t * (keep-1) / length)
        if max(alias, empirical) <= tolerance / 2:
            return t, alias, empirical
    return None, None, None


def budget_grid():
    rows = []
    for name, mass in {**CASES, **HOLDOUT}.items():
        for rate in (1, 6, 12):
            for length in (16, 32, 64):
                for keep in (4, 12):
                    errors = {t:audit(rate, mass, length, t, keep)[0]["max_prefix_error"]
                              for t in TILTS}
                    for tol in (1e-8,1e-11):
                        t, alias, budget = choose_tilt(rate, mass, length, keep, tol)
                        rows.append(dict(case=name, holdout=name in HOLDOUT, rate=rate,
                                         length=length, keep=keep, tolerance=tol, chosen=t,
                                         alias_budget=alias, empirical_roundoff=budget,
                                         chosen_error=errors.get(t), fixed20_error=errors[20],
                                         minimum_grid_error=min(errors.values()),
                                         any_grid_pass=min(errors.values()) <= tol))
    return rows


def describe(rows):
    picked = [row for row in rows if row["chosen"] is not None]
    return dict(conditions=len(rows), picks=len(picked),
                picks_within_tolerance=sum(r["chosen_error"] <= r["tolerance"] for r in picked),
                no_choice=len(rows)-len(picked),
                no_choice_but_grid_passes=sum(r["chosen"] is None and r["any_grid_pass"] for r in rows),
                fixed20_within_tolerance=sum(r["fixed20_error"] <= r["tolerance"] for r in rows))


def sincos(angle):
    """Decimal Taylor series; callers supply angles bounded by pi in magnitude."""
    neg_square = -angle*angle
    sin_term, cos_term = angle, D(1)
    sine, cosine = sin_term, cos_term
    j = 1
    while True:
        cos_term *= neg_square / ((2*j-1)*(2*j))
        sin_term *= neg_square / ((2*j)*(2*j+1))
        new_sine, new_cosine = sine + sin_term, cosine + cos_term
        if (sine, cosine) == (new_sine, new_cosine):
            return sine, cosine
        sine, cosine = new_sine, new_cosine
        j += 1


def decimal_dft_bin(t, precision):
    """Evaluate G(z)=exp((z+z^7)/2-1) directly; extract bin 63 from 64 samples."""
    with localcontext() as ctx:
        ctx.prec = precision
        length, k = 64, 63
        roots = [sincos(2 * PI * (u if u <= 32 else u-length) / length)
                 for u in range(length)]
        w1 = (-D(t)/length).exp() / 2
        w7 = (-D(t)*7/length).exp() / 2
        total = D(0)
        for u, (s1, c1) in enumerate(roots):
            s7, c7 = roots[(7*u) % length]
            mag = (c1*w1 + c7*w7 - 1).exp()
            imag_sin, imag_cos = sincos(s1*w1+s7*w7)
            inv_sin, inv_cos = roots[-k*u % length]
            total += mag * (imag_cos*inv_cos - imag_sin*inv_sin)
        return total / length * (D(t)*k/length).exp()


def split_reference(t):
    """Poisson splitting: independent unit/7-step counts each have mean 1/2."""
    with localcontext() as ctx:
        ctx.prec = 110
        pmf = [D("-.5").exp()]
        for i in range(1, 512):
            pmf.append(pmf[-1] / (2*i))
        def probability(k):
            return sum((pmf[j] * pmf[k-7*j] for j in range(k//7+1)), D(0))
        g = probability(63)
        wrap = sum((probability(k) * (-D(t)*((k-63)//64)).exp()
                    for k in range(127,512,64)), D(0))
        # Beyond 511 at least 74 total claims are required, then ratios <= 1/75.
        tail = (-D(1)).exp() / math.factorial(74) * 75 / 74 * (-D(8*t)).exp()
        return g, wrap, g+wrap, tail


def precision_ladder():
    rows = []
    for t in (0,10,20,40):
        g, wrap, folded, tail = split_reference(t)
        binary = audit(1, CASES["two-step"], 64, t, 12)[1][63]["estimate"]
        for digits in ("binary64",24,40,64,90):
            observed = D(binary) if digits == "binary64" else decimal_dft_bin(t, digits)
            with localcontext() as ctx:
                ctx.prec = 110
                delta = observed - folded
            rows.append(dict(tilt=t, precision=digits, observed=str(observed),
                             split_true=str(g), split_wrap=str(wrap), split_folded=str(folded),
                             split_tail_bound_approx=str(tail), subtraction_residual=str(delta)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results/followup"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = budget_grid()
    precision = precision_ladder()
    assert len(rows) == 180 and len(precision) == 20
    assert all(abs(D(r["subtraction_residual"])) < D("1e-65")
               for r in precision if r["precision"] == 90)
    write_csv(args.out/"budget.csv", rows)
    write_csv(args.out/"precision.csv", precision)
    summary = {name: describe(group) for name, group in (
        ("original", [r for r in rows if not r["holdout"]]),
        ("holdout", [r for r in rows if r["holdout"]]),
        ("all", rows))}
    write_json(args.out/"budget-summary.json", summary)
    for name, vals in summary.items():
        print(name, vals)
    for row in precision[-5:]:
        print(row["precision"], "at t=40:", f'{D(row["subtraction_residual"]):.6E}')


if __name__ == "__main__":
    main()
