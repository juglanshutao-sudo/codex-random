"""Upper-conditioned and reversed-drift experiments for Passage Clock."""
import argparse
from fractions import Fraction
import json
from math import lcm, sqrt
from pathlib import Path
from random import Random

from model import profiles, rational_bvp, transitions
from passage import seed_for, standard_error, wilson, write_table


def doob(left, right, h):
    down, up = [], []
    for i, (a, b) in enumerate(zip(left, right), start=1):
        down.append(a * h[i - 1] / h[i])
        up.append(b * h[i + 1] / h[i])
        if down[-1] + up[-1] != a + b:
            raise ArithmeticError(f"non-harmonic h at state {i}")
    return down, up


def integer_kernel(down, up):
    """Use integer draws; arbitrarily small rational transitions retain support."""
    kernel = []
    for a, b in zip(down, up):
        denominator = lcm(a.denominator, b.denominator)
        kernel.append((denominator, int(a * denominator), int((a + b) * denominator)))
    return kernel


def sample_batch(kernel, start, n, seed):
    rng = Random(seed)
    width = len(kernel) + 1
    hits = steps = upper_sum = upper_sq = 0
    for _ in range(n):
        position = start
        elapsed = 0
        while 0 < position < width:
            denominator, down, move = kernel[position - 1]
            draw = rng.randrange(denominator)
            if draw < down:
                position -= 1
            elif draw < move:
                position += 1
            elapsed += 1
        steps += elapsed
        if position == width:
            hits += 1
            upper_sum += elapsed
            upper_sq += elapsed**2
    return dict(hits=hits, steps=steps, upper_steps=upper_sum, upper_sq=upper_sq)


def biased_theory(width, start, up, hold):
    """Closed forms from the two-root first-passage generating function."""
    ratio = (1 - up) / up
    if ratio == 1:
        return Fraction(start,width), Fraction(width**2-start**2,3) / (1-hold)
    prob = (ratio**start - 1) / (ratio**width - 1)
    def term(k):
        return k * (ratio**k + 1) / (ratio**k - 1)
    duration = (term(width) - term(start)) / ((1 - 2*up) * (1-hold))
    return prob, duration


def experiment(config, output):
    summary, batches = [], []
    n, repeats = config["paths_per_batch"], config["batches"]
    if any(type(k) is not int or k < 1 for k in (n, repeats)):
        raise ValueError("batch and path counts must be positive integers")
    names = [case["name"] for case in config["cases"]]
    if not names or len(set(names)) != len(names):
        raise ValueError("supply nonempty cases with distinct names")
    for case in config["cases"]:
        name, start, width = case["name"], case["start"], case["width"]
        left, right = transitions(case)
        h, _, mean = profiles(left, right, rational_bvp)
        methods = {"doob": doob(left, right, h)}
        hold = 1 - left[0] - right[0]
        p = right[0] / (1-hold)
        homogeneous = len(set(left)) == len(set(right)) == 1
        if homogeneous:
            reference = biased_theory(width, start, p, hold)
            if reference != (h[start], mean[start]):
                raise ArithmeticError(f"closed-form mismatch for {name}")
            if p < Fraction(1,2):
                methods["reversed-drift"] = right, left
        for method, rates in methods.items():
            kernel = integer_kernel(*rates)
            for b in range(repeats):
                seed = seed_for(config["seed"], [name, method], b)
                batches.append(dict(case=name, method=method, batch=b, seed=seed, n=n,
                                    **sample_batch(kernel, start, n, seed)))
            rows = batches[-repeats:]
            def total(key):
                return sum(row[key] for row in rows)
            hits, paths = total("hits"), n*repeats
            if method == "doob" and hits != paths:
                raise AssertionError("conditioned path exited at zero")
            empirical = total("upper_steps") / hits if hits else None
            se = standard_error(total("upper_steps"),total("upper_sq"),hits)
            time_z = ((empirical-float(mean[start]))/se if se else None)
            row = dict(case=name, method=method, paths=paths, hits=hits,
                       transitions=total("steps"), exact_u=str(h[start]),
                       exact_upper_t=str(mean[start]), empirical_upper_t=empirical,
                       upper_t_se=se, upper_t_z=time_z, success_weight=None,
                       estimated_u=None, u_se=None, u_ci_lo=None, u_ci_hi=None,
                       u_z=None)
            if method == "reversed-drift":
                weight = (p/(1-p))**(width-start)
                low, high = wilson(hits, paths)
                phat = hits/paths
                proxy_se = sqrt(phat*(1-phat)/paths)
                estimate = weight * Fraction(hits,paths)
                row.update(success_weight=str(weight), estimated_u=float(estimate),
                           u_se=float(weight)*proxy_se, u_ci_lo=float(weight)*low,
                           u_ci_hi=float(weight)*high,
                           u_z=float((estimate-h[start])/weight)/proxy_se if proxy_se else None)
            summary.append(row)
    output.mkdir(parents=True, exist_ok=True)
    write_table(output/"conditioned-summary.csv",summary)
    write_table(output/"conditioned-batches.csv",batches)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("study.json"))
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    try:
        rows = experiment(json.loads(args.config.read_text()),args.out)
    except (ArithmeticError,OSError,ValueError,KeyError) as exc:
        parser.exit(2,f"Conditioned experiment failed: {exc}\n")
    print("case              method           upper hits / paths     conditional mean")
    for r in rows:
        mean = r["empirical_upper_t"]
        text = "missing" if mean is None else f"{mean:.3f}"
        print(f"{r['case']:16}  {r['method']:16} {r['hits']:6}/{r['paths']:<6}         {text}")


if __name__ == "__main__":
    main()
