"""Plan and audit a one-sided, distribution-free upper tolerance limit."""
import argparse
import csv
import json
import math
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

from scipy.stats import binom


def probability(value):
    number = float(value)
    if not 0 < number < 1:
        raise ValueError("content and confidence must lie strictly between 0 and 1")
    return number


def plan(n, content=0.95, confidence=0.95):
    """Ranks are 1-based; a missing rank means no qualifying order statistic."""
    p, gamma = probability(content), probability(confidence)
    if not isinstance(n, int) or n < 0:
        raise ValueError("batch count must be a nonnegative integer")
    with localcontext() as ctx:
        ctx.prec = 65
        dp, miss = Decimal(str(p)), 1 - Decimal(str(gamma))
        minimum = max(1, math.ceil(miss.ln() / dp.ln()))
        # Exact endpoint equality matters, e.g. p=.5, gamma=.75, n=2.
        if dp ** (minimum - 1) <= miss:
            minimum -= 1
        if dp ** minimum > miss:
            minimum += 1
    max_conf = -math.expm1(n * math.log(p))
    rank, achieved = None, None
    if n >= minimum:
        rank = min(n, int(binom.ppf(gamma, n, p)) + 1)
        achieved = float(binom.cdf(rank - 1, n, p))
    return dict(independent_batches=n, content=p, requested_confidence=gamma,
                minimum_batches=minimum, additional_batches=max(0, minimum - n),
                maximum_order_confidence=max_conf, rank=rank,
                confidence_floor=achieved)


def decimal_number(text):
    try:
        value = Decimal(text.strip())
    except (InvalidOperation, AttributeError) as error:
        raise ValueError(f"invalid decimal measurement {text!r}") from error
    if not value.is_finite() or abs(value.as_tuple().exponent) > 100 or len(value.as_tuple().digits) > 100:
        raise ValueError("measurement must be finite with at most 100 digits and exponent magnitude ≤100")
    return value


def audit(path, position, p, gamma, target, rounding, step):
    with localcontext() as ctx:
        ctx.prec = 512
        h = decimal_number(step)
        if rounding == "none" and h != 0:
            raise ValueError("unrounded data require grid step 0")
        if rounding != "none" and h <= 0:
            raise ValueError("rounded data require a positive grid step")
        with path.open(newline="", encoding="utf-8-sig") as stream:
            rows = csv.DictReader(stream)
            required = {"batch", "position", "reading"}
            if not rows.fieldnames or len(set(rows.fieldnames)) != len(rows.fieldnames) or not required.issubset(rows.fieldnames):
                raise ValueError("CSV needs unique headers including batch,position,reading")
            counts, selected, seen = Counter(), {}, set()
            for row in rows:
                b = (row.get("batch") or "").strip()
                pos = (row.get("position") or "").strip()
                if None in row or not b or not pos or (b, pos) in seen:
                    raise ValueError(f"line {rows.line_num}: blank, duplicate or malformed batch/position")
                seen.add((b, pos))
                v = decimal_number(row.get("reading"))
                if h and v % h:
                    raise ValueError(f"line {rows.line_num}: {v} is off the zero-origin grid")
                counts[b] += 1
                if pos == position:
                    selected[b] = v
        if not counts:
            raise ValueError("CSV contains no measurements")
        missing = sorted(counts.keys() - selected.keys())
        if missing:
            raise ValueError(f"predeclared position {position!r} missing from batch(es): {', '.join(missing[:8])}")
        design = plan(len(counts), p, gamma)
        adjustment = {"floor": h, "nearest": h / 2, "ceil": Decimal(0), "none": Decimal(0)}[rounding]
        if target == "reported":
            adjustment = Decimal(0)
        bound = None
        if design["rank"] is not None:
            bound = sorted(selected.values())[design["rank"] - 1] + adjustment
        return dict(design=design, target=target, position=position, rounding=rounding,
                    grid_step=str(h), grid_origin="0", rows=sum(counts.values()), repeats_range=[min(counts.values()), max(counts.values())],
                    cell_upper_adjustment=str(adjustment), upper_limit=str(bound) if bound is not None else None,
                    decision="available" if bound is not None else "collect independent batches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    design = actions.add_parser("plan", help="choose 1-based order and report shortfall")
    design.add_argument("--batches", type=int, required=True)
    analysis = actions.add_parser("audit", help="read batch,position,reading CSV")
    analysis.add_argument("csv", type=Path)
    analysis.add_argument("--position", required=True, help="measurement position declared before collection")
    analysis.add_argument("--target", choices=["latent", "reported"], required=True)
    analysis.add_argument("--rounding", choices=["none", "floor", "ceil", "nearest"], required=True)
    analysis.add_argument("--step", default="0", help="zero-origin decimal grid width")
    for sub in [design, analysis]:
        sub.add_argument("--content", type=float, default=.95)
        sub.add_argument("--confidence", type=float, default=.95)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            result = plan(args.batches, args.content, args.confidence)
        else:
            result = audit(args.csv, args.position, args.content, args.confidence,
                           args.target, args.rounding, args.step)
    except (OSError, ValueError, csv.Error, ArithmeticError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
