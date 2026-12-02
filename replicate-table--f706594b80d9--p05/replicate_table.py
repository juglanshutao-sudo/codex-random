#!/usr/bin/env python3
"""Produce weighted ACS person counts and within-group percentages with 80-replicate SDR errors."""
import argparse
import ast
from contextlib import contextmanager
import csv
from dataclasses import dataclass, field
import gzip
import io
import json
import math
import operator
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


WEIGHTS = ["PWGTP", *[f"PWGTP{i}" for i in range(1, 81)]]
OPS = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
       ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}


class InputError(ValueError):
    """An actionable problem with the input data or analysis definition."""


def unique_keys(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise InputError(f"Duplicate definition key {name!r}")
        result[name] = value
    return result


class Predicate:
    """Compile the documented integer comparison grammar into row predicates."""
    def __init__(self, expression):
        self.columns = set()
        if not isinstance(expression, str):
            raise InputError("Each predicate must be a string")
        try:
            self.test = self.condition(ast.parse(expression, mode="eval").body)
        except SyntaxError as exc:
            raise InputError(f"Invalid expression {expression!r}: {exc.msg}") from exc

    def operand(self, node):
        if isinstance(node, ast.Name):
            self.columns.add(node.id)
            return operator.itemgetter(node.id)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return lambda row: node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) and type(node.operand.value) is int:
            return lambda row: -node.operand.value
        raise InputError("Comparison operands must be column names or integer literals")

    def condition(self, node):
        if isinstance(node, ast.Constant) and type(node.value) is bool:
            return lambda row: node.value
        if isinstance(node, ast.BoolOp):
            parts = [self.condition(part) for part in node.values]
            combine = all if isinstance(node.op, ast.And) else any
            return lambda row: combine(part(row) for part in parts)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            part = self.condition(node.operand)
            return lambda row: not part(row)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and
                node.func.id == "missing" and len(node.args) == 1 and not node.keywords and
                isinstance(node.args[0], ast.Name)):
            get = self.operand(node.args[0])
            return lambda row: get(row) is None
        if isinstance(node, ast.Compare) and all(type(op) in OPS for op in node.ops):
            values = [self.operand(n) for n in [node.left, *node.comparators]]
            comparisons = [OPS[type(op)] for op in node.ops]

            def matches(row):
                left = values[0](row)
                for compare, get in zip(comparisons, values[1:]):
                    right = get(row)
                    if left is None or right is None or not compare(left, right):
                        return False
                    left = right
                return True
            return matches
        raise InputError("Use integer comparisons, and/or/not, missing(COLUMN), True or False")


def read_definition(path):
    doc = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    required = {"title", "universe", "target"}
    if not isinstance(doc, dict) or not required <= doc.keys() or doc.keys() - (required | {"groups"}):
        raise InputError("Definition needs title, universe, target and optional groups")
    if not isinstance(doc["title"], str) or not doc["title"].strip():
        raise InputError("Title must be a nonempty string")
    groups = doc.get("groups", {})
    if not isinstance(groups, dict) or any(not k.strip() or k == "All" for k in groups):
        raise InputError("Groups must map nonempty unique labels to predicates; All is reserved")
    return doc


@contextmanager
def open_people(path, member):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            files = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if member is None:
                if len(files) != 1:
                    raise InputError("ZIP needs exactly one CSV, or select a person CSV with --member")
                member = files[0]
            if files.count(member) != 1:
                raise InputError(f"Missing or ambiguous ZIP CSV member {member!r}")
            with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                yield stream, member
        return
    if member:
        raise InputError("--member applies to ZIP input")
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield stream, None


@dataclass
class Domain:
    sample_universe: int = 0
    sample_target: int = 0
    base: list = field(default_factory=lambda: [0] * 81)
    count: list = field(default_factory=lambda: [0] * 81)

    def add(self, weights, is_target):
        self.sample_universe += 1
        self.base = list(map(operator.add, self.base, weights))
        if is_target:
            self.sample_target += 1
            self.count = list(map(operator.add, self.count, weights))


def uncertainty(estimates):
    """Return reportable standard error, MOE and the interpretation status."""
    if estimates[0] == 0:
        return None, None, "zero_estimate_use_gvf"
    squared = math.fsum((rep - estimates[0]) ** 2 for rep in estimates[1:])
    if squared == 0:
        return None, None, "zero_sdr_verify_control_or_use_gvf"
    se = math.sqrt(squared / 20)
    return se, 1.645 * se, "ok"


def summarize(label, domain):
    base, count = domain.base, domain.count
    count_se, count_moe, count_status = uncertainty(count)
    zero = [i for i in range(1, 81) if base[i] == 0]
    percent = 100 * count[0] / base[0] if base[0] else None
    percent_se = percent_moe = None
    if percent is None:
        percent_status = "zero_full_base"
    elif zero:
        percent_status = "zero_replicate_base"
    else:
        ratios = [100 * n / d for n, d in zip(count, base)]
        percent_se, percent_moe, percent_status = uncertainty(ratios)
    return {"group": label, "sample_universe": domain.sample_universe, "sample_target": domain.sample_target,
            "base": base[0], "count": count[0], "count_se": count_se, "count_moe90": count_moe,
            "count_status": count_status, "percent": percent, "percent_se": percent_se,
            "percent_moe90": percent_moe, "percent_status": percent_status,
            "zero_replicate_bases": ",".join(map(str, zero)),
            "negative_replicate_bases": sum(d < 0 for d in base[1:])}


def calculate(stream, doc):
    universe = Predicate(doc["universe"])
    target = Predicate(doc["target"])
    groups = {k: Predicate(v) for k, v in doc.get("groups", {}).items()}
    fields = set.union(universe.columns, target.columns, *(p.columns for p in groups.values()))
    reader = csv.reader(stream, strict=True)
    header = next(reader, [])
    if len(set(header)) != len(header) or "" in header:
        raise InputError("Duplicate or blank CSV header")
    absent = (set(WEIGHTS) | fields) - set(header)
    if absent:
        raise InputError(f"Missing columns (person weights required): {', '.join(sorted(absent))}")
    positions = {name: i for i, name in enumerate(header)}
    weight_columns = [positions[k] for k in WEIGHTS]
    field_columns = {key: positions[key] for key in fields}
    rt = positions.get("RT")
    domains = {k: Domain() for k in ["All", *groups]}
    records = 0
    for cells in reader:
        records += 1
        line = reader.line_num
        if len(cells) != len(header):
            raise InputError(f"CSV line {line}: expected {len(header)} fields, got {len(cells)}")
        if rt is not None and cells[rt].strip() != "P":
            raise InputError(f"CSV line {line}: expected person record RT=P")
        try:
            values = {k: int(cells[i]) if cells[i].strip() else None for k, i in field_columns.items()}
            weights = [int(cells[i]) for i in weight_columns]
        except ValueError as exc:
            raise InputError(f"CSV line {line}: expected integer codes and 81 integer weights ({exc})") from exc
        if weights[0] < 1:
            raise InputError(f"CSV line {line}: PWGTP must be at least 1")
        if not universe.test(values):
            continue
        labels = [name for name, predicate in groups.items() if predicate.test(values)]
        if groups and len(labels) != 1:
            reason = "overlap: " + ", ".join(labels) if labels else "uncovered universe record"
            raise InputError(f"CSV line {line}: group {reason}")
        selected = target.test(values)
        domains["All"].add(weights, selected)
        for label in labels:
            domains[label].add(weights, selected)
    return domains, records


def emit_table(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def save_results(out, doc, summary, rows, domains):
    if out.exists():
        raise InputError(f"Output already exists: {out}. Choose a new directory.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".replicate-", dir=out.parent) as parent:
        staged = Path(parent) / "result"
        staged.mkdir()
        for name, value in [("definition", doc), ("summary", summary)]:
            (staged / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (staged / "table.csv").open("w", newline="", encoding="utf-8") as f:
            emit_table(f, rows)
        with (staged / "replicates.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["group", "weight", "base", "count", "percent"])
            for label, domain in domains.items():
                for key, base, count in zip(WEIGHTS, domain.base, domain.count):
                    writer.writerow([label, key, base, count, 100 * count / base if base else None])
        staged.rename(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="ACS 2023 one-year person CSV, .csv.gz or .zip")
    p.add_argument("--definition", type=Path, required=True, help="analysis JSON")
    p.add_argument("--member", help="person CSV name within a multi-CSV ZIP")
    p.add_argument("--out", type=Path, help="new directory for table, definition, summary and replicate estimates; defaults to CSV on stdout")
    args = p.parse_args()
    try:
        doc = read_definition(args.definition)
        with open_people(args.input, args.member) as (stream, member):
            domains, records = calculate(stream, doc)
        rows = [summarize(key, domain) for key, domain in domains.items()]
        if args.out:
            summary = {"title": doc["title"], "input_file": args.input.name, "zip_member": member,
                       "input_rows": records, "universe_rows": domains["All"].sample_universe,
                       "target_rows": domains["All"].sample_target, "replicate_count":80,
                       "percent_unit":"percentage points for SE and MOE", "confidence_level":0.90,
                       "method":"ACS person successive difference replication; full-estimate centering; 4/80; z=1.645"}
            save_results(args.out, doc, summary, rows, domains)
            print(f"{doc['title']} | {records:,} input people | {args.out / 'table.csv'}", file=sys.stderr)
        else:
            emit_table(sys.stdout, rows)
    except (ValueError, OSError, EOFError, BadZipFile, csv.Error) as exc:
        p.exit(2, f"replicate-table: {exc}\n")


if __name__ == "__main__":
    main()
