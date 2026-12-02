"""Check the CLI's saved JSON using independent US-gallon and calorimetry formulas."""
from decimal import Decimal as D, localcontext
import json
from pathlib import Path
import sys

with localcontext() as ctx:
    ctx.prec = 48
    # US gallon is 231 cubic inches. Inch definition 2.54 cm, 1000 cm³ per litre.
    flow_lpm = 2 * 231 * D("2.54") ** 3 / 1000
    delta_f = D(105 - 65)
    delta_k = delta_f / D("1.8")
    energy_per_litre_kj = D("4.186") * delta_k
    kw = energy_per_litre_kj * flow_lpm / 60
    refs = [("dF", delta_f), ("dK", delta_k), ("L/min", flow_lpm),
            ("kW", kw), ("kWh", kw / 6)]
    rows = json.loads(Path(sys.argv[1]).read_text())
    assert len(rows) == len(refs)
    for row, (symbol, expected) in zip(rows, refs):
        assert row["unit"] == symbol
        numerator, _, denominator = row["exact"].partition("/")
        actual = D(numerator) / D(denominator or "1")
        diff = abs(actual / expected - 1)
        assert diff < D("1e-40") and abs(D(row["value"]) / expected - 1) < D("1e-10")
        print(f"{symbol:6} reference {expected:.12f}  displayed {row['value']:>14}  exact relative error {diff:.1E}")
