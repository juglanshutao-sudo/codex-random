"""Explain conservative row-group pruning for one local Parquet file."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import json
import math
from pathlib import Path
import sys

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

COMPARISONS = {
    "eq": pc.equal, "ne": pc.not_equal, "lt": pc.less,
    "le": pc.less_equal, "gt": pc.greater, "ge": pc.greater_equal,
}
UNARY = {"is-null", "not-null", "is-nan"}
TIME_SCALE = {"s": 10**9, "ms": 10**6, "us": 1000, "ns": 1}
PARQUET_UNIT = {"milliseconds": "ms", "microseconds": "us", "nanoseconds": "ns"}


@dataclass(frozen=True)
class Predicate:
    column: str
    leaf: int
    op: str
    dtype: pa.DataType
    scalar: object
    physical_unit: str | None

    def label(self):
        suffix = f" {self.scalar}" if self.scalar is not None else ""
        return f"{self.column} ({self.dtype}) {self.op}{suffix}"


def bind(file, tokens):
    if len(tokens) < 2:
        raise ValueError("each --where needs COLUMN OP and a value for comparisons")
    name, op, *values = tokens
    if op not in COMPARISONS and op not in UNARY:
        raise ValueError(f"unknown operator {op!r}; see --help")
    if len(values) != int(op in COMPARISONS):
        raise ValueError(f"wrong number of values for {op!r}")
    field = file.schema_arrow.get_field_index(name)
    if field < 0:
        raise ValueError(f"unknown or ambiguous top-level column {name!r}")
    dtype = file.schema_arrow.field(field).type
    supported = [pa.types.is_integer, pa.types.is_boolean, pa.types.is_string,
                 pa.types.is_large_string, pa.types.is_decimal, pa.types.is_date32,
                 pa.types.is_timestamp, pa.types.is_float32, pa.types.is_float64]
    if not any(test(dtype) for test in supported):
        raise ValueError(f"unsupported type for {name!r}: {dtype}")
    leaves = [i for i in range(len(file.schema)) if file.schema.column(i).path == name]
    if len(leaves) != 1:
        raise ValueError(f"ambiguous physical column path {name!r}")
    physical = file.schema.column(leaves[0])
    unit = PARQUET_UNIT.get(json.loads(physical.logical_type.to_json()).get("timeUnit"))
    if op == "is-nan" and not pa.types.is_floating(dtype):
        raise ValueError("is-nan requires a floating-point column")
    scalar = None
    if values:
        try:
            scalar = pc.cast(pa.scalar(values[0]), dtype)
        except (ValueError, OverflowError) as e:
            raise ValueError(f"invalid {dtype} literal {values[0]!r}: {e}") from e
        if pa.types.is_floating(dtype) and not math.isfinite(scalar.as_py()):
            raise ValueError("comparison literals must be finite; use is-nan for NaN")
    return Predicate(name, leaves[0], op, dtype, scalar, unit)


def ordered_literal(pred):
    """Compare typed values without rounding timestamps or high-precision decimals."""
    if pa.types.is_timestamp(pred.dtype) or pa.types.is_date32(pred.dtype):
        return pred.scalar.value
    value = pred.scalar.as_py()
    if pa.types.is_decimal(pred.dtype):
        # After binding, the Arrow decimal is exactly a multiple of its unit.
        return int(Fraction(value) * Fraction(10) ** pred.dtype.scale)
    return value


def discrete_domain(dtype):
    """Inclusive limits in the comparison units of ordered_literal."""
    if pa.types.is_boolean(dtype):
        return 0, 1
    if pa.types.is_decimal(dtype):
        maximum = 10 ** dtype.precision - 1
        return -maximum, maximum
    if pa.types.is_unsigned_integer(dtype):
        return 0, 2 ** dtype.bit_width - 1
    if pa.types.is_signed_integer(dtype) or pa.types.is_timestamp(dtype) or pa.types.is_date32(dtype):
        size = 2 ** (dtype.bit_width - 1)
        return -size, size - 1
    return None


def column_conflict(predicates):
    """Return an emptiness proof for one column, or None when a match is possible."""
    ops = {p.op for p in predicates}
    if "is-null" in ops:
        if ops != {"is-null"}:
            return "is-null requires null; another condition requires a non-null match"
        return None
    ordered = ops & {"eq", "lt", "le", "gt", "ge"}
    if "is-nan" in ops:
        if ordered:
            return "NaN cannot satisfy equality or ordered comparison to a finite literal"
        # NaN satisfies every allowed ne literal and not-null.
        return None

    lower, upper, excluded = [], [], set()
    for p in predicates:
        if p.scalar is None:
            continue
        v = ordered_literal(p)
        if p.op in {"eq", "gt", "ge"}:
            lower.append((v, p.op == "gt"))
        if p.op in {"eq", "lt", "le"}:
            upper.append((v, p.op != "lt"))
        if p.op == "ne":
            excluded.add(v)
    # For equal values, prefer an open endpoint to a closed one.
    domain = discrete_domain(predicates[0].dtype)
    if domain:
        lo, hi = domain
        if lower:
            v, strict = max(lower)
            lo = max(lo, v + int(strict))
        if upper:
            v, inclusive = min(upper)
            hi = min(hi, v - int(not inclusive))
        if lo > hi:
            return "bounds leave no representable value of this type"
        if hi - lo + 1 <= len(excluded) and all(v in excluded for v in range(lo, hi + 1)):
            return "ne conditions exclude every representable value in the intersection"
    elif lower and upper:
        lo, low_open = max(lower)
        hi, high_closed = min(upper)
        if lo > hi or (lo == hi and (low_open or not high_closed)):
            return "lower and upper bounds are disjoint"
        if lo == hi and lo in excluded:
            return "ne excludes the only value in the intersection"
    return None


def query_conflicts(predicates):
    columns = defaultdict(list)
    for i, pred in enumerate(predicates):
        columns[pred.column].append((i, pred))
    conflicts = []
    for column, entries in columns.items():
        reason = column_conflict([p for _, p in entries])
        if reason:
            conflicts.append({"column": column, "predicates": [i for i, _ in entries], "reason": reason})
    return conflicts


def decision(pred, group):
    """Return (skip, reason), using only the footer of this row group."""
    if group.num_rows == 0:
        return True, "empty group"
    stats = group.column(pred.leaf).statistics
    if stats is None:
        return False, "statistics absent"
    nulls = stats.null_count if stats.has_null_count else None
    if nulls is not None and not 0 <= nulls <= group.num_rows:
        return False, "inconsistent null count"
    if pred.op == "is-null":
        return nulls == 0, f"null count = {nulls}" if nulls is not None else "null count unknown"
    if nulls == group.num_rows:
        return True, f"all {nulls} rows are null"
    if pred.op == "not-null":
        return False, f"null count = {nulls}" if nulls is not None else "null count unknown"
    if pred.op == "is-nan":
        return False, "footer provides no NaN count"
    if not stats.has_min_max:
        return False, "minimum/maximum unavailable"
    try:
        if pa.types.is_timestamp(pred.dtype):
            if stats.physical_type != "INT64" or not pred.physical_unit:
                return False, "unrecognized timestamp bounds"
            scale = TIME_SCALE[pred.physical_unit]
            lo, hi = stats.min_raw * scale, stats.max_raw * scale
            target = pred.scalar.value * TIME_SCALE[pred.dtype.unit]
            bounds = f"[{stats.min_raw}, {stats.max_raw}] {pred.physical_unit} since epoch"
        else:
            lo, hi = stats.min, stats.max
            target = pred.scalar.as_py()
            bounds = f"[{lo!r}, {hi!r}]"
        if not lo <= hi:
            return False, "unordered or NaN bounds"
        if pred.op == "ne" and pa.types.is_floating(pred.dtype):
            return False, f"{bounds}; NaN may satisfy ne"
        excluded = {"eq": target < lo or target > hi, "ne": lo == hi == target,
                    "lt": lo >= target, "le": lo > target,
                    "gt": hi <= target, "ge": hi < target}
        skip = excluded[pred.op]
        return skip, f"{bounds} {'excludes all matches' if skip else 'allows a match'}"
    except (ValueError, TypeError, OverflowError, NotImplementedError):
        return False, "bounds unavailable in comparable representation"


def actual_matches(file, group_index, predicates):
    """Always visit every row in this group. No metadata-based filtering."""
    columns = list(dict.fromkeys(p.column for p in predicates))
    count = 0
    for batch in file.iter_batches(row_groups=[group_index], columns=columns, batch_size=65536):
        combined = None
        for pred in predicates:
            array = batch.column(pred.column)
            if pred.op == "is-null":
                matched = pc.is_null(array)
            elif pred.op == "not-null":
                matched = pc.is_valid(array)
            elif pred.op == "is-nan":
                matched = pc.is_nan(array)
            else:
                matched = COMPARISONS[pred.op](array, pred.scalar)
            combined = matched if combined is None else pc.and_kleene(combined, matched)
        count += pc.sum(combined).as_py() or 0
    return count


def explain(path, filters, verify):
    with pq.ParquetFile(path) as file:
        predicates = [bind(file, spec) for spec in filters]
        conflicts = query_conflicts(predicates)
        entries = []
        for i in range(file.num_row_groups):
            group = file.metadata.row_group(i)
            reasons = [decision(p, group) for p in predicates]
            item = {"group": i, "rows": group.num_rows,
                    "compressed_column_bytes": sum(group.column(j).total_compressed_size
                                                   for j in range(group.num_columns)),
                    "decision": "skip" if conflicts or any(skip for skip, _ in reasons) else "keep",
                    "rules": [{"predicate": j, "excluded": skip, "reason": reason}
                              for j, (skip, reason) in enumerate(reasons)]}
            if verify:
                item["matching_rows"] = actual_matches(file, i, predicates)
            entries.append(item)
    skipped = [e for e in entries if e["decision"] == "skip"]
    summary = {"groups": len(entries), "skipped_groups": len(skipped),
               "rows": sum(e["rows"] for e in entries),
               "skipped_rows": sum(e["rows"] for e in skipped),
               "skipped_compressed_column_bytes": sum(e["compressed_column_bytes"] for e in skipped)}
    if verify:
        summary.update(matching_rows=sum(e["matching_rows"] for e in entries),
                       wrongly_skipped_rows=sum(e["matching_rows"] for e in skipped),
                       kept_empty_groups=sum(e["matching_rows"] == 0 and e["decision"] == "keep"
                                             for e in entries))
    return {"file": str(path), "predicates": [p.label() for p in predicates],
            "constraint_conflicts": conflicts, "verified": verify, "summary": summary, "row_groups": entries}


def display(report):
    print(f"{report['file']}  |  " + " AND ".join(report["predicates"]))
    for conflict in report["constraint_conflicts"]:
        clauses = ", ".join(f"#{i+1}" for i in conflict["predicates"])
        print(f"All groups excluded by {conflict['column']} ({clauses}): {conflict['reason']}.")
    print("GROUP  PLAN     ROWS   " + ("MATCHES  " if report["verified"] else "") + "EVIDENCE")
    for g in report["row_groups"]:
        matches = f"{g['matching_rows']:7}  " if report["verified"] else ""
        evidence = " / ".join(f"#{r['predicate']+1} {r['reason']}" for r in g["rules"])
        print(f"{g['group']:5}  {g['decision'].upper():4}  {g['rows']:7}  {matches}{evidence}")
    s = report["summary"]
    print(f"Skip {s['skipped_groups']}/{s['groups']} groups, {s['skipped_rows']}/{s['rows']} rows, "
          f"{s['skipped_compressed_column_bytes']} compressed column bytes (footer estimate).")
    if report["verified"]:
        print(f"Full scan: {s['matching_rows']} matches, {s['wrongly_skipped_rows']} wrongly skipped, "
              f"{s['kept_empty_groups']} kept groups had no matches.")


def pack_where_args(arguments, parser):
    # A typed comparison consumes its literal even if it looks like a CLI flag.
    # Give argparse one attached value per clause after recognizing that grammar.
    packed = []
    tokens = iter(arguments)
    for token in tokens:
        if token.startswith("--where="):
            parser.error("use --where COLUMN OP [VALUE]")
        if token != "--where":
            packed.append(token)
            continue
        try:
            column, operator = next(tokens), next(tokens)
            clause = [column, operator]
            if operator in COMPARISONS:
                clause.append(next(tokens))
        except StopIteration:
            parser.error("--where requires COLUMN OP and one literal for comparisons")
        packed.append("--where=" + json.dumps(clause))
    return packed


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("file", type=Path)
    parser.add_argument("--where", metavar="COLUMN OP [VALUE]", action="append", type=json.loads, required=True,
                        help="COLUMN OP [VALUE]; repeat for AND. Operators: eq, ne, lt, le, "
                             "gt, ge, is-null, not-null, is-nan.")
    parser.add_argument("--verify", action="store_true", help="independently scan all predicate rows")
    parser.add_argument("--json", action="store_true", help="emit machine-readable report")
    args = parser.parse_args(pack_where_args(sys.argv[1:], parser))
    try:
        report = explain(args.file, args.where, args.verify)
    except (OSError, ValueError, OverflowError, pa.ArrowException) as exc:
        parser.exit(2, f"sieve: {exc}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        display(report)
    return int(bool(report["summary"].get("wrongly_skipped_rows")))


if __name__ == "__main__":
    sys.exit(main())
