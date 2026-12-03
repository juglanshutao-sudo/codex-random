"""Reproduce the review's three different starts and inspect the TV maximizers."""
import argparse
from csv import writer
from fractions import Fraction
from pathlib import Path

from deal_bias import DEFAULT, PRIMARY, cut_layers, law, rules_for, tv, uniform

CASES = {
    "registered": (DEFAULT, (Fraction(1, 16), *PRIMARY, Fraction(15, 16))),
    "alternating": ("RB" * 6, PRIMARY),
    "six_card": ("RRRBRB", (Fraction(1, 2),)),
}


def witness(actual, fair):
    """Exact event E={x:P(x)>U(x)} attaining TV = P(E)-U(E)."""
    event = tuple(x for x in fair if actual.get(x, 0) > fair[x])
    actual_mass = sum((actual.get(x, 0) for x in event), Fraction())
    fair_mass = sum((fair[x] for x in event), Fraction())
    return event, actual_mass, fair_mass


def study():
    for case, (deck, qs) in CASES.items():
        rules = rules_for(deck)
        kernels = cut_layers(deck, {name: rules[name] for name in ("cyclic", "snake")})
        fair = uniform(deck)
        for q in qs:
            laws = {rule: law(layers, q) for rule, layers in kernels.items()}
            difference = tv(laws["snake"], fair) - tv(laws["cyclic"], fair)
            between = tv(laws["snake"], laws["cyclic"])
            for name, actual in laws.items():
                event, actual_mass, fair_mass = witness(actual, fair)
                yield (case, deck, q, name, " ".join(",".join(map(str, x)) for x in event),
                       actual_mass, fair_mass, actual_mass - fair_mass, difference, between)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out", required=True, type=Path, help="new CSV path")
    out = args.parse_args().out
    try:
        with out.open("x", newline="", encoding="utf-8") as file:
            csv = writer(file, lineterminator="\n")
            csv.writerow(["case","deck","q","rule","positive_excess_event","actual_event_mass",
                          "fair_event_mass","tv","snake_minus_cyclic","tv_between_rules"])
            csv.writerows(study())
    except OSError as error:
        args.error(str(error))
    print(out)


if __name__ == "__main__":
    main()
