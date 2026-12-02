"""V0. Inspect framing in the public CEDA fixture and exercise the grid risk."""
from collections import Counter
from decimal import Decimal
import gzip
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "examples/CEDA00USA_R_20182100000_23H_15S_MO.rnx.gz"


def main():
    flags = Counter()
    boundaries = []
    with gzip.open(SOURCE, "rt", encoding="ascii") as f:
        for line in f:
            if line.startswith(">"):
                flag, count = int(line[31]), int(line[32:35])
                flags[flag] += 1
                boundaries.append(line[2:29])
                for _ in range(count):
                    assert not next(f).startswith(">"), "incomplete record"
    print("CEDA epoch flags:", dict(flags))
    print("First and last:", boundaries[0], boundaries[-1])

    # At a 100 ns drift, float timestamp subtraction loses the residual in 2026.
    a = Decimal("1796126400.0000000")
    b = Decimal("1796126400.0000001")
    print("Float difference (s):", float(b) - float(a))
    print("Decimal difference (s):", b - a)
    assert b - a == Decimal("0.0000001")
    print("Blank-time event frame:", repr(">" + " " * 30 + "4" + "  2"))


if __name__ == "__main__":
    main()
