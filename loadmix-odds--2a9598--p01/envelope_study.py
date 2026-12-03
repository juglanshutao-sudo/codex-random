"""Predefined sensitivity contrasts with exact corner witnesses and sign fractions."""
import argparse
from dataclasses import asdict, replace
from fractions import Fraction as F
from pathlib import Path

from envelope import envelope
from loadmix import WITNESS, case_file, json_text, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    x = case_file(WITNESS)
    scenarios = {
        "base": x,
        "event_complement": replace(x, light=1-x.light, heavy=1-x.heavy, odds_ratio=1/x.odds_ratio),
        "protection": replace(x, odds_ratio=F(1,2)),
        "flat_load": replace(x, heavy=x.light),
        "null_effect": replace(x, odds_ratio=F(1)),
    }
    windows = {"all": ((0,1),(0,1)), "near_matched": (("9/20","11/20"),("9/20","11/20")),
               "unequal": (("7/10","4/5"),("1/5","3/10")),
               "fixed_old": (("3/4","3/4"),(0,1)), "point": (("3/4","3/4"),("1/4","1/4"))}
    rows, cases = [], []
    for name, case in scenarios.items():
        for window, (u,v) in windows.items():
            result = envelope(case,u,v)
            rows.append({"scenario": name, "window": window,
                         "min_difference": result["minimum"]["crude_difference"],
                         "max_difference": result["maximum"]["crude_difference"],
                         **result["direction_share"], "reversal_fraction": result["opposite_to_conditional_share"]})
            cases.append({"scenario": name, "window": window, "input": asdict(case), **result})
    args.output.mkdir(exist_ok=True, parents=True)
    table(args.output / "envelopes.csv",rows)
    (args.output / "envelopes.json").write_text(json_text(cases),encoding="utf-8")
    print(f"{len(rows)} rectangles with exact extrema, witnesses and direction fractions")


if __name__ == "__main__":
    main()
