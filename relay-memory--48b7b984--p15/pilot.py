"""V0 pilot. The hand-computed endpoint expectations precede the run."""
from fractions import Fraction as Q
from pathlib import Path
from relay import read_case, trace, write_csv
import argparse


def pilot(out):
    rs, _, _ = read_case(Path(__file__).parent / "inputs/two.json")
    h = Q(3, 2)
    paths = {"direct": ([-1, h], "00"), "via_saturation": ([-1, 4, h], "11"),
             "return_to_three": ([-1, 3, 1, 2, 1, 3], "11"),
             "hold_at_beta": ([-1, 3, 1, 1], "10")}
    rows = []
    for name, (path, expected) in paths.items():
        endpoints, _ = trace(rs, path)
        for row in endpoints:
            rows.append(dict(case=name, **row))
        if endpoints[-1]["bits"] != expected or any(row["hamming"] for row in endpoints):
            raise AssertionError((name, endpoints))
    write_csv(out, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    pilot(parser.parse_args().output)
