#!/usr/bin/env python3
"""Command-line entry point for the Ballot Belt research instrument."""
import argparse
import json

from belt import at, distributions, human_rate, minimum_design, plan, risk_level, upper
from experiment import write_study


def main():
    parser = argparse.ArgumentParser(description="Exact finite-lot single-sample acceptance and confidence belts.")
    sub = parser.add_subparsers(dest="action", required=True)
    for name, help_text in (
        ("risk", "Audit a proposed acceptance cutoff."),
        ("plan", "Choose the largest cutoff at a bad-lot boundary."),
        ("belt", "Invert a one-sided test after inspection."),
    ):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("N", type=int, help="lot size (1..500)")
        cmd.add_argument("n", type=int, help="sample size without replacement")
        if name in ("risk", "plan"):
            cmd.add_argument("D", type=int, help="number of defects in a hypothesized bad lot")
        if name == "risk":
            cmd.add_argument("c", type=int, help="accept if observed count <= c; -1 means never")
        else:
            cmd.add_argument("--beta", default="1/10", help="consumer risk budget, e.g. 0.10 or 1/10")
        if name == "belt":
            cmd.add_argument("x", type=int, help="observed defects")
    design = sub.add_parser("design", help="Find the minimum draw satisfying producer and consumer risk limits.")
    design.add_argument("N", type=int, help="finite lot size (1..500)")
    design.add_argument("good", type=int, help="maximum defects in a good lot")
    design.add_argument("bad", type=int, help="minimum defects in a bad lot, strictly above good")
    design.add_argument("--alpha", default="1/20", help="maximum probability of rejecting a good lot")
    design.add_argument("--beta", default="1/10", help="maximum probability of accepting a bad lot")
    study = sub.add_parser("study", help="Reproduce PREREG.md and write paired data, violations and summary.")
    study.add_argument("--out", required=True, help="output directory; replaces the three named study products")
    args = parser.parse_args()
    try:
        if args.action == "study":
            result = write_study(args.out)
        elif args.action == "design":
            plans = minimum_design(args.N, args.good, args.bad, args.alpha, args.beta)
            result = dict(N=args.N, good_at_most=args.good, bad_at_least=args.bad,
                          alpha=str(risk_level(args.alpha)), beta=str(risk_level(args.beta)),
                          search_n=[1, args.N], plans=plans)
        elif args.action == "risk":
            exact, approx = distributions(args.N, args.n, args.D)
            result = dict(N=args.N, n=args.n, D=args.D, accept_at_most=args.c,
                          exact_accept=human_rate(at(exact, args.c)),
                          binomial_predicted_accept=human_rate(at(approx, args.c)))
        elif args.action == "plan":
            beta = risk_level(args.beta)
            ce, cb, rh, rb, pb = plan(args.N, args.n, args.D, beta)
            result = dict(N=args.N, n=args.n, bad_at_least=args.D, beta=str(beta),
                          exact=dict(cutoff=ce, actual=human_rate(rh)),
                          binomial=dict(cutoff=cb, actual=human_rate(rb), predicted=human_rate(pb)),
                          binomial_exceeds_budget=rb > beta)
        else:
            beta = risk_level(args.beta)
            exact, approx = upper(args.N, args.n, args.x, beta)
            result = dict(N=args.N, n=args.n, observed=args.x, nominal_coverage=str(1-beta),
                          exact_upper_defects=exact, binomial_upper_defects=approx)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
