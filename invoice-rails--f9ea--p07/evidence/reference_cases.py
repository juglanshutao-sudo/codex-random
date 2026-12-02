"""Reproduce the R040/R120 comparisons at exact boundaries with a decimal oracle."""
from decimal import Decimal as D
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from invoice import audit

doc = (Path(__file__).resolve().parents[1] / "fixtures/mixed.xml").read_bytes()
print("rule | raw target | declared | strict pass | within published ±0.02")
cases = [
    ("R040", b">2</cbc:Amount>", D("20") * D("10") / 100, ["1.97", "1.98", "2", "2.02", "2.03"]),
    ("R120", b">18.28</cbc:LineExtensionAmount>", D("3") * D("23.70") / 4 + D("0.50"), ["18.25", "18.26", "18.28", "18.29", "18.30"]),
]
for rule, token, target, amounts in cases:
    for amount in amounts:
        field = b">" + amount.encode() + token[token.index(b"<"):]
        data = doc.replace(token, field, 1)
        check = next(r for r in audit(data)["checks"] if r["rule"].endswith(rule))
        result = check["reference_comparison"]
        applies = target - D("0.02") <= D(amount) <= target + D("0.02")
        assert D(result["unrounded_target"]) == target
        assert result["within_tolerance"] == applies
        print(rule, target, amount, check["pass"], applies, sep=" | ")
