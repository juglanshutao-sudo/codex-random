"""Regression checks through the serialized user-facing CLI for both review cases."""
import json
import subprocess
import sys
import tempfile
from decimal import Decimal, localcontext
from math import factorial
from pathlib import Path

from compound import audit


def reproduce():
    result = []
    here = Path(__file__).resolve().parent
    originals = json.loads((here/"results/followup/v1-bounds.json").read_text())
    for case in originals:
        step = int(next(iter(case["mass"])))
        rate = case["rate"]
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work)/"inspect.json"
            command = [sys.executable, "-B", str(here/"run.py"), "inspect", "--mass",
                       f"{step}:1", "--rate", str(rate), "--length", "2", "--keep", "1",
                       "--bucket", "0", "--tilt", "64", "--json", str(dest)]
            receipt = subprocess.check_output(command, text=True).splitlines()[1]
            row = json.loads(dest.read_text())["inspected"]
        # A positive Poisson count beyond last with the right parity is a lower witness.
        n = case["reference_last"] // step + 1
        if (n * step) % 2:
            n += 1
        with localcontext() as ctx:
            ctx.prec = 65
            witness = ((-Decimal(rate) - 64 * (n*step//2)).exp() *
                       Decimal(rate)**n / factorial(n))
        decimal_bound = row["omitted_wrap_bound_decimal"]
        assert Decimal(row["omitted_wrap_bound"]) >= Decimal(decimal_bound) >= witness
        assert ("omitted <= " + decimal_bound) in receipt
        assert (witness == 0) == (row["omitted_wrap_bound"] == 0) == (rate == 0)
        result.append(dict(**case, witness_count=n, witness=str(witness),
                           after_numeric=row["omitted_wrap_bound"], after_decimal=decimal_bound,
                           terminal=receipt))
    for mass, bucket in [({0:1}, 0), ({128:1}, 1)]:
        _, rows, _ = audit(1, mass, 2, 64, 1)
        assert rows[bucket]["omitted_wrap_bound_decimal"] == "0"
    return result


if __name__ == "__main__":
    print(json.dumps(reproduce(), indent=2))
