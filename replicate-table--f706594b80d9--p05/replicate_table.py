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
    allowed = required | {"groups", "domains", "contrasts"}
    if not isinstance(doc, dict) or not required <= doc.keys() or doc.keys() - allowed:
        raise InputError("Definition needs title, universe, target and optional groups, domains, contrasts")
    if not isinstance(doc["title"], str) or not doc["title"].strip():
        raise InputError("Title must be a nonempty string")
    labels = {"All"}
    for key in ("groups", "domains"):
        entries = doc.get(key, {})
        if not isinstance(entries, dict) or any(not k.strip() or k in labels for k in entries):
            raise InputError(f"{key} must have unique nonempty labels across groups and domains; All is reserved")
        labels.update(entries)
    contrasts = doc.get("contrasts", {})
    if not isinstance(contrasts, dict):
        raise InputError("contrasts must map labels to [left domain, right domain]")
    for label, pair in contrasts.items():
        if not label.strip() or not isinstance(pair, list) or len(pair) != 2:
            raise InputError(f"Contrast {label!r} needs a label and [left domain, right domain]")
        for name in pair:
            if not isinstance(name, str) or name not in labels:
                raise InputError(f"Contrast {label!r} refers to unknown domain {name!r}")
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
    return paired_uncertainty(estimates)


def paired_uncertainty(estimates):
    squared = math.fsum((rep - estimates[0]) ** 2 for rep in estimates[1:])
    if squared == 0:
        return None, None, "zero_sdr_verify_control_or_use_gvf"
    se = math.sqrt(squared / 20)
    return se, 1.645 * se, "ok"


def percentages(domain):
    return [100 * n / d if d else None for n, d in zip(domain.count, domain.base)]


def compare_domains(doc, domains):
    results, audit = [], []
    for label, (left, right) in doc.get("contrasts", {}).items():
        lhs, rhs = percentages(domains[left]), percentages(domains[right])
        differences = [a - b if a is not None and b is not None else None for a, b in zip(lhs, rhs)]
        zero = [i for i in range(1, 81) if differences[i] is None]
        se = moe = None
        if differences[0] is None:
            status = "zero_full_base"
        elif zero:
            status = "zero_replicate_base"
        elif left == right:
            se = moe = 0.0
            status = "identical_domain"
        elif lhs[0] == 0 or rhs[0] == 0:
            status = "zero_component_review_variance"
        else:
            se, moe, status = paired_uncertainty(differences)
        results.append({"contrast": label, "left": left, "right": right, "left_percent": lhs[0],
                        "right_percent": rhs[0], "difference_pp": differences[0], "se_pp": se,
                        "moe90_pp": moe, "status": status, "zero_replicate_bases": ",".join(map(str, zero))})
        audit.extend({"contrast": label, "weight": weight, "left_percent": a, "right_percent": b,
                      "difference_pp": delta} for weight, a, b, delta in zip(WEIGHTS, lhs, rhs, differences))
    return results, audit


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
        ratios = percentages(domain)
        percent_se, percent_moe, percent_status = uncertainty(ratios)
    return {"group": label, "sample_universe": domain.sample_universe, "sample_target": domain.sample_target,
            "base": base[0], "count": count[0], "count_se": count_se, "count_moe90": count_moe,
            "count_status": count_status, "percent": percent, "percent_se": percent_se,
            "percent_moe90": percent_moe, "percent_status": percent_status,
            "zero_replicate_bases": ",".join(map(str, zero)),
            "negative_replicate_bases": sum(d < 0 for d in base[1:])}


def decimal_cell(text, column, line, *, nullable=False):
    value = text.strip()
    if nullable and not value:
        return None
    digits = value[1:] if value.startswith(("+", "-")) else value
    if not digits.isascii() or not digits.isdecimal():
        raise InputError(f"CSV line {line}: {column} expected a decimal integer, got {text!r}")
    try:
        return int(value)
    except ValueError as exc:
        raise InputError(f"CSV line {line}: {column} decimal integer exceeds supported length") from exc


def calculate(stream, doc):
    universe = Predicate(doc["universe"])
    target = Predicate(doc["target"])
    groups = {k: Predicate(v) for k, v in doc.get("groups", {}).items()}
    comparisons = {k: Predicate(v) for k, v in doc.get("domains", {}).items()}
    predicates = [universe, target, *groups.values(), *comparisons.values()]
    fields = set.union(*(p.columns for p in predicates))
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
    domains = {k: Domain() for k in ["All", *groups, *comparisons]}
    records = 0
    for cells in reader:
        records += 1
        line = reader.line_num
        if len(cells) != len(header):
            raise InputError(f"CSV line {line}: expected {len(header)} fields, got {len(cells)}")
        if rt is not None and cells[rt].strip() != "P":
            raise InputError(f"CSV line {line}: expected person record RT=P")
        values = {k: decimal_cell(cells[i], k, line, nullable=True) for k, i in field_columns.items()}
        weights = [decimal_cell(cells[i], name, line) for name, i in zip(WEIGHTS, weight_columns)]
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
        labels.extend(name for name, predicate in comparisons.items() if predicate.test(values))
        for label in labels:
            domains[label].add(weights, selected)
    return domains, records


def emit_table(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def save_results(out, doc, summary, rows, domains, contrasts, contrast_audit):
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
        if contrasts:
            for name, records in [("contrasts.csv", contrasts), ("contrast_replicates.csv", contrast_audit)]:
                with (staged / name).open("w", newline="", encoding="utf-8") as f:
                    emit_table(f, records)
        staged.rename(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="ACS 2023 one-year person CSV, .csv.gz or .zip")
    p.add_argument("--definition", type=Path, required=True, help="analysis JSON")
    p.add_argument("--member", help="person CSV name within a multi-CSV ZIP")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--report", choices=("table", "contrasts"), default="table", help="CSV to print on stdout")
    output.add_argument("--out", type=Path, help="new directory for table, definition, summary and replicate estimates; defaults to CSV on stdout")
    args = p.parse_args()
    try:
        doc = read_definition(args.definition)
        if args.report == "contrasts" and not doc.get("contrasts"):
            raise InputError("--report contrasts needs at least one contrast in the definition")
        with open_people(args.input, args.member) as (stream, member):
            domains, records = calculate(stream, doc)
        rows = [summarize(key, domain) for key, domain in domains.items()]
        contrasts, contrast_audit = compare_domains(doc, domains)
        if args.out:
            summary = {"title": doc["title"], "input_file": args.input.name, "zip_member": member,
                       "input_rows": records, "universe_rows": domains["All"].sample_universe,
                       "target_rows": domains["All"].sample_target, "replicate_count":80,
                       "percent_unit":"percentage points for SE and MOE", "confidence_level":0.90,
                       "method":"ACS person successive difference replication; full-estimate centering; 4/80; z=1.645"}
            if contrasts:
                summary["contrast_unit"] = "percentage points (left minus right) with paired 80-replicate SDR"
                summary["contrast_count"] = len(contrasts)
            save_results(args.out, doc, summary, rows, domains, contrasts, contrast_audit)
            print(f"{doc['title']} | {records:,} input people | {args.out / 'table.csv'}", file=sys.stderr)
        else:
            emit_table(sys.stdout, contrasts if args.report == "contrasts" else rows)
    except (ValueError, OSError, EOFError, BadZipFile, csv.Error) as exc:
        p.exit(2, f"replicate-table: {exc}\n")


if __name__ == "__main__":
    main()
