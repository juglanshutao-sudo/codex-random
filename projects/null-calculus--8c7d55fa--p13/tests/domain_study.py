"""Predeclared factorial study of nullable domains and positive-only filters."""
import csv
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checker import check
from nullcheck import load_case

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["case", "domain_rows", "eligible", "expression_equivalent", "where_equivalent",
              "expression_differences", "where_differences", "sqlite_rows"])


def run(name, case, expected):
    r = check(case, verify=True)
    observed = [r["domain_rows"], r["examined_rows"], r["expression"]["equivalent"],
                r["where"]["equivalent"], r["expression"]["difference_rows"],
                r["where"]["difference_rows"], r["sqlite"]["checked_rows"]]
    assert observed == expected, (name, observed, expected)
    out.writerow([name, *["undetermined" if x is None else x for x in observed]])


for mask in range(4):
    case = load_case("examples/billing.json")
    for bit, col in enumerate(("booked", "invoiced")):
        case["domains"][col] = ["CNY", "USD"] + ([None] if mask & (1 << bit) else [])
    sizes = [(4, 0, 0), (6, 2, 2), (6, 2, 2), (9, 5, 4)]
    rows, expr, where = sizes[mask]
    run(f"billing-null-mask-{mask}", case, [rows, rows, not expr, not where, expr, where, rows])

case = load_case("examples/payroll-scope.json")
for label, condition, expected in [
        ("all", "TRUE", [5, 5, False, False, 2, 1, 5]),
        ("nonnegative", "hours >= 0", [5, 3, True, True, 0, 0, 5]),
        ("empty", "hours > 100", [5, 0, None, None, 0, 0, 5])]:
    run(f"payroll-{label}", {**case, "assume": condition}, expected)

case = load_case("examples/shipping.json")
run("shipping-filter", case, [4, 4, False, True, 1, 0, 4])
for side in ("left", "right"):
    case[side] = f"NOT ({case[side]})"
run("shipping-under-not", case, [4, 4, False, False, 1, 1, 4])
