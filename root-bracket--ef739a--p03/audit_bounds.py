"""Independent, stdlib-only audit of rational data behind every serialized bound."""
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys

def audit(file):
    comparisons = relative = abs_violations = ratio_violations = 0
    with gzip.open(file, "rt") as data:
        for raw in data:
            row = json.loads(raw)
            for pair, box in zip(row["pairs"], row["intervals"]):
                comparisons += 1
                root, predicted = F(pair["root"]), F(pair["predicted_shift"])
                lo, hi = F(box["lo"])-root, F(box["hi"])-root
                err = max(abs(predicted-lo), abs(predicted-hi))
                abs_violations += F(pair["error_upper"]) < err
                if lo * hi > 0:
                    relative += 1
                    bound = err/min(abs(lo), abs(hi))
                    ratio_violations += F(pair["relative_error_upper"]) < bound
                else:
                    assert pair["relative_error_upper"] is None
    print(f"absolute bounds {comparisons}, rounded below exact bound {abs_violations}")
    print(f"relative bounds {relative}, rounded below exact bound {ratio_violations}")
    return abs_violations + ratio_violations


if __name__ == "__main__":
    sys.exit(bool(audit(Path(sys.argv[1]))))
