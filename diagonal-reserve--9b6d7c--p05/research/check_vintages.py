"""Check the exported RAA rolling workbook against the original long-form source."""
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

here = Path(__file__).resolve().parent
report = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent/"evidence"/"raa-rolling"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


source = {(int(r["origin"]), int(r["development"])): Fraction(r["values"])
          for r in rows(here/"raa-source.csv")}
factors = rows(report/"vintage_factors.csv")
scores = rows(report/"vintage_holdouts.csv")
calendar = rows(report/"vintages.csv")
summary = json.loads((report/"summary.json").read_text())["rolling"]
assert [int(r["as_of"]) for r in calendar] == list(range(1981, 1990))
assert len(factors) == 9*9 and len(scores) == 54
actual_errors = []
flat_errors = []
evidence = []
for year in range(1981, 1990):
    multipliers = {}
    for row in [f for f in factors if int(f["as_of"]) == year]:
        age = int(row["from_age"])
        # Pair adjacent recorded calendar years within each source accident year.
        eligible = [(source[ay, cal-1], end) for (ay, cal), end in source.items()
                    if cal <= year and cal-ay == age and (ay, cal-1) in source]
        denom = sum(x for x, _ in eligible)
        numer = sum(y for _, y in eligible)
        assert (int(row["pairs"]), Fraction(row["denominator"]), Fraction(row["numerator"])) == (
            len(eligible), denom, numer)
        if denom:
            multipliers[age] = numer/denom
            assert Fraction(row["factor"]) == round(numer/denom, 10)
        else:
            assert row["status"] == "no_pairs"
    errors = []
    base = []
    this_year = [s for s in scores if int(s["as_of"]) == year]
    assert sorted(int(s["origin"]) for s in this_year) == list(range(1981, year+2))
    for row in this_year:
        ay = int(row["origin"])
        assert int(row["calendar"]) == year+1
        actual = source[ay, year+1]
        assert Fraction(row["actual"]) == actual
        if ay > year:
            assert row["status"] == "new_origin"
        elif year-ay+1 not in multipliers:
            assert row["status"] == "no_pairs"
        else:
            expected = source[ay, year] * multipliers[year-ay+1]
            assert Fraction(row["predicted"]) == round(expected,2)
            assert Fraction(row["error_exact"]) == expected - actual
            assert Fraction(row["baseline_error_exact"]) == source[ay, year] - actual
            errors.append(expected-actual)
            base.append(source[ay, year]-actual)
    count = len(errors)
    r = calendar[year-1981]
    assert int(r["scored"]) == count and int(r["existing_with_actual"]) == year-1980
    assert r["mae"] == "" if not errors else Fraction(r["mae"]) == round(sum(map(abs,errors))/count,2)
    actual_errors.extend(errors)
    flat_errors.extend(base)
    evidence.append([year, len(this_year), count])

pooled = summary["pooled"]
n = len(actual_errors)
mae = sum(map(abs, actual_errors))/n
baseline = sum(map(abs, flat_errors))/n
bias = sum(actual_errors)/n
assert (int(pooled["scored"]), Fraction(pooled["coverage_pct"])) == (n, 80)
assert [Fraction(pooled[k]) for k in ("mae","same_cells_latest_mae","mean_signed_error")] == [
    round(v,2) for v in (mae,baseline,bias)]
print(json.dumps({"verified_factors":len(factors), "verified_holdout_rows":len(scores),
                  "cutoff_rows_scored":evidence, "pooled_cells":n,
                  "exact_mae":str(mae), "exact_baseline_mae":str(baseline),
                  "exact_bias":str(bias)}, indent=2))
