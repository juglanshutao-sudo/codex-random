#!/usr/bin/env python3
"""Post-hoc finite-horizon comparisons using one independently chosen threshold per shift."""
import argparse
import shutil
import tempfile
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path

from alarm import (Rule, display, metrics, order, prepare, probability, propagate, read_design,
                   save_csv, schedule)


@dataclass(frozen=True)
class Mixture:
    conservative: Rule
    sensitive: Rule
    sensitive_share: Fraction

    def combine(self, a, b):
        return (1 - self.sensitive_share) * a + self.sensitive_share * b


def fixed(rule):
    return Mixture(rule, rule, Fraction(0))


def match(rules, risk, target):
    """Find adjacent attainable null risks around target. Never extrapolate."""
    for i, conservative in enumerate(rules):
        lo = risk[conservative]
        if lo == target:
            return fixed(conservative)
        if lo < target:
            if i == 0:
                return None
            sensitive = rules[i-1]
            weight = (target - lo) / (risk[sensitive] - lo)
            return Mixture(conservative, sensitive, weight)
    return None


def evaluate_mix(mixture, measures):
    if mixture is None:
        return dict.fromkeys(("early", "entered", "window", "late", "no_alarm",
                              "conditional", "miss_conditional"))
    a, b = measures[mixture.conservative], measures[mixture.sensitive]
    m = {k: mixture.combine(a[k], b[k]) for k in ("early", "entered", "window", "late", "no_alarm")}
    m["conditional"] = m["window"] / m["entered"] if m["entered"] else None
    m["miss_conditional"] = 1 - m["conditional"] if m["entered"] else None
    return m


def experiment(design, budgets):
    policies, outcomes, comparisons = [], [], []
    experiments = []
    for budget in budgets:
        d = replace(design, budget=budget)
        null, risk, selected, _ = prepare(d)
        for name, target in (("deterministic_cap", budget), ("match_budget", budget),
                             ("match_selected_cusum", risk[selected["cusum"]])):
            pair = {}
            for family, rules in d.rules.items():
                mix = (fixed(selected[family]) if name == "deterministic_cap"
                       else match(rules, risk, target))
                pair[family] = mix
                policies.append(dict(budget=budget, comparison=name, target=target, family=family,
                                     status="available" if mix else "unattainable",
                                     conservative=mix.conservative.label if mix else None,
                                     sensitive=mix.sensitive.label if mix else None,
                                     sensitive_share=mix.sensitive_share if mix else None,
                                     risk_conservative=risk[mix.conservative] if mix else None,
                                     risk_sensitive=risk[mix.sensitive] if mix else None,
                                     realized_null_fa=mix.combine(risk[mix.conservative],
                                                                  risk[mix.sensitive]) if mix else None))
            experiments.append((budget, name, pair))
    rules_needed = {r for _, _, pair in experiments for mix in pair.values() if mix
                    for r in (mix.conservative, mix.sensitive)}
    for p in design.ps:
        for length in design.lengths:
            ps = schedule(design, p, length)
            measures = {rule: metrics(null[rule] if p == design.p0 else propagate(rule, ps),
                                      design.start, length) for rule in rules_needed}
            for budget, name, pair in experiments:
                key = dict(budget=budget, comparison=name, p=p, length=length)
                values = {}
                for family, mix in pair.items():
                    m = evaluate_mix(mix, measures)
                    values[family] = m["conditional"]
                    outcomes.append(dict(**key, family=family, **m))
                c, r = values["cusum"], values["run"]
                comparisons.append(dict(**key, **values,
                                        cusum_minus_run=c-r if c is not None and r is not None else None,
                                        higher=order(c, r)))
    return policies, outcomes, comparisons


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", type=Path)
    ap.add_argument("--budget", action="append", help="repeat to scan budgets; default is config.budget")
    ap.add_argument("--fractions", action="store_true", help="write exact rational output")
    ap.add_argument("--out", type=Path, required=True, help="new output directory")
    args = ap.parse_args()
    try:
        d = read_design(args.config)
        budgets = sorted({probability(x, "--budget") for x in args.budget}) if args.budget else [d.budget]
        if args.out.exists() or args.out.is_symlink():
            raise ValueError("output directory already exists")
        policies, outcomes, comparisons = experiment(d, budgets)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            stage = Path(tmp)/"results"
            stage.mkdir()
            for name, rows in (("policies", policies), ("outcomes", outcomes), ("comparison", comparisons)):
                save_csv(stage/(name+".csv"), rows, args.fractions)
            shutil.copyfile(args.config, stage/"input.json")
            stage.rename(args.out)
        print("Post-hoc sensitivity; one independent threshold assignment before each shift.")
        print(f"{len(policies)} policies, {len(outcomes)} outcome rows, {len(comparisons)} comparisons.")
        for r in comparisons:
            if (r["p"], r["length"]) == d.focus:
                print(f"budget={display(r['budget'])} {r['comparison']} "
                      f"cusum={display(r['cusum'])}, run={display(r['run'])}, higher={r['higher']}")
    except (OSError, KeyError, ValueError) as exc:
        ap.exit(2, f"input/output error: {exc}\n")


if __name__ == "__main__":
    main()
