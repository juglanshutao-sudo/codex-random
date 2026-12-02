"""Exploratory refinement of the exponent boundaries after the primary experiment."""
import argparse
from itertools import product
from pathlib import Path

from octave import outcome, run_case, write_table


def scan(out):
    samples = []
    transitions = []
    for b, ratio in product((.00005, .0002, .001), (.5, 2., 8.)):
        previous = None
        for index in range(121):
            decay = index/40
            _, _, result = run_case(220, b, b*ratio, decay)
            hit = outcome(result)
            samples.append({"b_low": b, "b_ratio": ratio, "decay": decay,
                            "tet_held_hz": result["tet"]["held_hz"],
                            "first_held_hz": result["first"]["held_hz"],
                            "multi_held_hz": result["multi"]["held_hz"], "pass": int(hit)})
            if previous is not None and hit != previous:
                left, right = (index-1)/40, decay
                while right-left > 1.e-6:
                    mid = (left+right)/2
                    if outcome(run_case(220, b, b*ratio, mid)[2]) == previous:
                        left = mid
                    else:
                        right = mid
                transitions.append({"b_low": b, "b_ratio": ratio, "left_p": left,
                                    "right_p": right, "left_pass": int(previous),
                                    "right_pass": int(hit)})
            previous = hit
    out.mkdir(parents=True, exist_ok=True)
    write_table(out/"exponent-scan.csv", samples)
    write_table(out/"exponent-crossings.csv", transitions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    scan(parser.parse_args().out)
