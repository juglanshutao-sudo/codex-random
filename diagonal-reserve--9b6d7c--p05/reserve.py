"""Annual volume-weighted chain ladder. Money and factors stay rational internally."""
import argparse
import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory


def number(text, *, monetary):
    pattern = r"[0-9]+(?:\.[0-9]{1,2})?" if monetary else r"[0-9]+(?:\.[0-9]+)?"
    if re.fullmatch(pattern, text) is None:
        raise ValueError(f"invalid {'amount' if monetary else 'factor'}: {text!r}")
    return Fraction(text)


def fmt(value, places=2):
    if value is None:
        return ""
    units = round(value * 10 ** places)
    whole, fraction = divmod(abs(units), 10 ** places)
    return f"{'-' if units < 0 else ''}{whole}.{fraction:0{places}}"


def load_csv(path):
    raw = path.read_bytes()
    with io.StringIO(raw.decode("utf-8-sig"), newline="") as stream:
        rows = csv.reader(stream, strict=True)
        header = next(rows, [])
        width = len(header) - 1
        if width < 1 or header != ["origin", *map(str, range(1, width + 1))]:
            raise ValueError("expected header origin,1,2,... with consecutive development ages")
        triangle = {}
        for row in rows:
            if len(row) != len(header) or not re.fullmatch(r"[1-9]\d{3}", row[0]):
                raise ValueError(f"line {rows.line_num}: invalid accident year or column count")
            origin = int(row[0])
            if origin in triangle:
                raise ValueError(f"line {rows.line_num}: duplicate origin {origin}")
            amounts = []
            for age, cell in enumerate(row[1:], 1):
                try:
                    amounts.append(number(cell.strip(), monetary=True) if cell.strip() else None)
                except ValueError as exc:
                    raise ValueError(f"origin {origin} age {age}: {exc}") from exc
            triangle[origin] = amounts
        if not triangle:
            raise ValueError("triangle has no rows")
    return dict(sorted(triangle.items())), width, hashlib.sha256(raw).hexdigest()


def observed_at(triangle, as_of):
    observed = {}
    for origin, row in triangle.items():
        if origin > as_of:
            continue
        known = row[:as_of - origin + 1]
        if None in known:
            raise ValueError(f"origin {origin} age {known.index(None)+1}: missing at valuation {as_of}")
        observed[origin] = known
    if not observed:
        raise ValueError(f"no accident years at valuation {as_of}")
    return observed


def fit(observed, width):
    links = {}
    totals = []
    pairs = []
    for age in range(1, width):
        denom = numer = Fraction(0)
        count = 0
        for origin, row in observed.items():
            if len(row) <= age:
                continue
            start, end = row[age-1:age+1]
            count += 1
            denom += start
            numer += end
            pairs.append((age, age+1, origin, origin+age-1, origin+age,
                          fmt(start), fmt(end), fmt(end-start)))
        status = "no_pairs" if count == 0 else "zero_denominator" if denom == 0 else "ok"
        factor = numer / denom if status == "ok" else None
        links[age] = (factor, status)
        totals.append((age, age+1, count, fmt(denom), fmt(numer), fmt(factor, 10), status))
    return links, totals, pairs


def reconciliation(latest, ultimate):
    if ultimate is None:
        return None
    return round(ultimate, 2) - latest - round(ultimate - latest, 2)


def project(observed, links, width, tail):
    cells = []
    reserves = []
    ultimates = []
    displayed_outstanding = Fraction(0)
    for origin, row in observed.items():
        value = row[-1]
        status = "observed"
        for age in range(1, width+1):
            if age <= len(row):
                value = row[age-1]
            elif value is not None:
                link, reason = links[age-1]
                status = "projected" if link is not None else f"{reason}:{age-1}->{age}"
                value = value * link if link is not None else None
            cells.append((origin, age, origin+age-1, fmt(value), status))
        ultimate = value * tail if value is not None else None
        outstanding = ultimate - row[-1] if ultimate is not None else None
        reserves.append((origin, len(row), fmt(row[-1]), fmt(ultimate), fmt(outstanding),
                         "ok" if ultimate is not None else status,
                         fmt(reconciliation(row[-1], ultimate)),
                         str(ultimate) if ultimate is not None else "",
                         str(outstanding) if outstanding is not None else ""))
        if ultimate is not None:
            ultimates.append(ultimate)
            displayed_outstanding += round(outstanding, 2)
    latest = sum(row[-1] for row in observed.values())
    total = sum(ultimates) if len(ultimates) == len(reserves) else None
    return cells, reserves, {
        "origins": len(reserves), "estimable_origins": len(ultimates),
        "latest": fmt(latest), "ultimate": fmt(total) or None,
        "outstanding": fmt(total-latest) if total is not None else None,
        "display_adjustment": fmt(reconciliation(latest, total)) or None,
        "ultimate_exact": str(total) if total is not None else None,
        "outstanding_exact": str(total-latest) if total is not None else None,
        "ultimate_row_sum_adjustment": (
            fmt(round(total, 2)-sum(round(u, 2) for u in ultimates)) if total is not None else None
        ),
        "outstanding_row_sum_adjustment": (
            fmt(round(total-latest, 2)-displayed_outstanding) if total is not None else None
        )
    }


@dataclass(frozen=True)
class Score:
    calendar: int
    origin: int
    age: int
    baseline: Fraction | None
    predicted: Fraction | None
    actual: Fraction | None
    status: str

    def export(self):
        error = self.predicted - self.actual if self.status == "scored" else None
        base_error = self.baseline - self.actual if self.status == "scored" else None
        return (self.calendar, self.origin, self.age, fmt(self.baseline), fmt(self.predicted),
                fmt(self.actual), fmt(error), fmt(base_error), self.status,
                str(error) if error is not None else "", str(base_error) if base_error is not None else "")


FACTOR_FIELDS = "from_age,to_age,pairs,denominator,numerator,factor,status"
SCORE_FIELDS = ("calendar,origin,age,baseline,predicted,actual,pred_minus_actual,"
                "baseline_minus_actual,status,error_exact,baseline_error_exact")


def score_next(triangle, observed, links, width, as_of):
    results = []
    for origin, row in triangle.items():
        age = as_of+2-origin
        if not 1 <= age <= width:
            continue
        actual = row[age-1]
        predicted = baseline = None
        if origin not in observed:
            status = "new_origin"
        else:
            baseline = observed[origin][-1]
            link, status = links[age-1]
            predicted = baseline * link if link is not None else None
            if actual is None:
                status = "missing_actual" if link is not None else f"{status}+missing_actual"
            elif link is not None:
                status = "scored"
        results.append(Score(as_of+1, origin, age, baseline, predicted, actual, status))
    return results


def metrics(scores):
    existing = [s for s in scores if s.status != "new_origin"]
    with_actual = sum(s.actual is not None for s in existing)
    matched = [s for s in existing if s.status == "scored"]
    errors = [s.predicted-s.actual for s in matched]
    n = len(errors)
    return {
        "existing_due": len(existing), "existing_with_actual": with_actual,
        "missing_actual": len(existing)-with_actual, "unestimable_with_actual": with_actual-n,
        "new_origins": len(scores)-len(existing), "scored": n,
        "coverage_pct": fmt(Fraction(100*n, with_actual)) if with_actual else None,
        "mae": fmt(sum(abs(e) for e in errors)/n) if n else None,
        "same_cells_latest_mae": fmt(sum(abs(s.baseline-s.actual) for s in matched)/n) if n else None,
        "mean_signed_error": fmt(sum(errors)/n) if n else None,
    }


def rolling_report(triangle, width, start, end, end_factors, end_scores):
    vintages = []
    factors = []
    all_scores = []
    for cutoff in range(start, end+1):
        if cutoff == end:
            factor_rows, scores = end_factors, end_scores
        else:
            observed = observed_at(triangle, cutoff)
            links, factor_rows, _ = fit(observed, width)
            scores = score_next(triangle, observed, links, width, cutoff)
        vintages.append({"as_of": cutoff, "target_calendar": cutoff+1, **metrics(scores)})
        factors.extend((cutoff, *row) for row in factor_rows)
        all_scores.extend(scores)
    tables = [
        ("vintages", ",".join(vintages[0]), (r.values() for r in vintages)),
        ("vintage_factors", "as_of,"+FACTOR_FIELDS, factors),
        ("vintage_holdouts", "as_of,"+SCORE_FIELDS,
         ((s.calendar-1, *s.export()) for s in all_scores)),
    ]
    summary = {"from_as_of": start, "through_as_of": end, "cutoffs": len(vintages),
               "pooled": metrics(all_scores)}
    return tables, summary


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)


def run(path, as_of, tail_text, output, backtest_from=None):
    if not 1000 <= as_of <= 9999:
        raise ValueError("as-of must be a four-digit calendar year")
    if backtest_from is not None and not 1000 <= backtest_from <= as_of:
        raise ValueError("backtest-from must be a four-digit year no later than as-of")
    tail = number(tail_text, monetary=False)
    if tail == 0:
        raise ValueError("tail factor must be positive")
    if output.exists():
        raise ValueError(f"output already exists: {output}; choose a new directory")
    triangle, width, source_hash = load_csv(path)
    observed = observed_at(triangle, as_of)
    links, factors, pairs = fit(observed, width)
    cells, reserves, totals = project(observed, links, width, tail)
    scores = score_next(triangle, observed, links, width, as_of)
    coverage = {"calendar_year": as_of+1, **metrics(scores)}
    summary = dict(as_of=as_of, tail=tail_text, source_sha256=source_hash, totals=totals, next_diagonal=coverage)
    tables = [
        ("factors", FACTOR_FIELDS, factors),
        ("pairs", "from_age,to_age,origin,from_calendar,to_calendar,start,end,increment", pairs),
        ("triangle", "origin,age,calendar,cumulative,status", cells),
        ("reserves", "origin,latest_age,latest,ultimate,outstanding,status,display_adjustment,ultimate_exact,outstanding_exact", reserves),
        ("holdout", SCORE_FIELDS, (s.export() for s in scores))
    ]
    if backtest_from is not None:
        extra, summary["rolling"] = rolling_report(triangle, width, backtest_from, as_of, factors, scores)
        tables.extend(extra)
    # Publish only after all files are complete, on the same filesystem.
    with TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "report"
        stage.mkdir()
        for name, header, data in tables:
            write_csv(stage / f"{name}.csv", header, data)
        (stage / "summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
        stage.rename(output)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triangle", type=Path, help="CSV with header origin,1,2,...")
    parser.add_argument("--as-of", type=int, required=True, help="last calendar year visible to fitting")
    parser.add_argument("--tail", required=True, help="positive multiplier from final age to ultimate")
    parser.add_argument("--out", type=Path, required=True, help="new directory under an existing parent")
    parser.add_argument("--backtest-from", type=int, metavar="YEAR",
                        help="refit each year from YEAR through --as-of and score the following diagonal")
    args = parser.parse_args()
    try:
        summary = run(args.triangle, args.as_of, args.tail, args.out, args.backtest_from)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"reserve: {exc}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
