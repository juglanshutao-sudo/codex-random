#!/usr/bin/env python3
"""Infer dimensions from a system of equations. Run --help for CLI usage."""
import argparse
import json
import sys
from pathlib import Path

from algebra import reduce_system
from language import BASES, UNITS, ModelError, compile_model


def strings(mapping):
    return {key: str(value) for key, value in mapping.items() if value}


def dimension_text(units, params=None):
    pairs = [(key, units[key]) for key in BASES if key in units]
    pairs.extend((f"D[{key}]", power) for key, power in (params or {}).items())
    return " ".join(key if str(power) == "1" else f"{key}^({power})" for key, power in pairs) or "1"


def infer(source):
    names, constraints = compile_model(source)
    pivots, free, conflict = reduce_system(names, [(c.lhs, c.rhs) for c in constraints])
    rows = [
        {"id": i+1, "line": c.line, "column": c.column, "reason": c.reason, "source": c.source,
         "lhs": strings(c.lhs), "rhs": strings(c.rhs)}
        for i, c in enumerate(constraints)
    ]
    report = {"status": "inconsistent" if conflict else ("parametric" if free else "unique"),
              "variables": names, "rank": len(pivots), "constraints": rows}
    if conflict:
        report["conflict"] = {"residual": strings(conflict.rhs),
                              "terms": [{"id": i+1, "weight": str(weight)}
                                        for i, weight in sorted(conflict.proof.items())]}
    else:
        report["free_dimensions"] = free
        report["solution"] = {}
        for name in names:
            if name in pivots:
                row = pivots[name]
                units = row.rhs
                params = {n: -row.lhs[n] for n in free if n in row.lhs}
            else:
                units, params = {}, {name: 1}
            report["solution"][name] = {"si": strings(units), "parameters": strings(params),
                                        "display": dimension_text(units, params)}
    return report


def describe(report, show_constraints):
    rows = report["constraints"]
    lines = [f"{report['status']} | {len(report['variables'])} variables, {len(rows)} constraints, rank {report['rank']}"]
    if report["status"] == "inconsistent":
        conflict = report["conflict"]
        lines.append(f"Combining these constraints gives 1 = {dimension_text(conflict['residual'])}:")
        for term in conflict["terms"]:
            row = rows[term["id"]-1]
            lines.append(f"  {term['weight']:>4} × #{row['id']} at {row['line']}:{row['column']} ({row['reason']})")
            lines.append(f"         {row['source']}")
    else:
        for name in report["free_dimensions"]:
            lines.append(f"D[{name}] is an arbitrary SI dimension vector.")
        for name, solution in report["solution"].items():
            lines.append(f"  {name} = {solution['display']}")
    if show_constraints:
        lines.append("Source constraints (products of variable dimensions = SI dimensions):")
        for row in rows:
            left = dimension_text({}, row["lhs"])
            lines.append(f"  #{row['id']} {row['line']}:{row['column']} {left} = {dimension_text(row['rhs'])} ({row['reason']})")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", nargs="?", help="UTF-8 .uq file, or - for standard input")
    ap.add_argument("--json", action="store_true", help="emit source constraints and exact exponents as JSON")
    ap.add_argument("--constraints", action="store_true", help="also print normalized source constraints")
    ap.add_argument("--units", action="store_true", help="list the known unit symbols")
    args = ap.parse_args()
    if args.units:
        print("\n".join(f"{name:5} {dimension_text(value)}" for name, value in sorted(UNITS.items())))
        return 0
    if args.model is None:
        ap.error("specify a model file or - for standard input")
    try:
        source = sys.stdin.read() if args.model == "-" else Path(args.model).read_text(encoding="utf-8")
        report = infer(source)
    except (OSError, UnicodeError, ModelError) as exc:
        report = {"status": "error", "message": str(exc), "file": args.model}
        if isinstance(exc, ModelError):
            report.update(line=exc.line, column=exc.col, source=exc.source)
        if args.json:
            print(json.dumps(report, ensure_ascii=False))
        elif isinstance(exc, ModelError):
            display_column = len(exc.source[:exc.col - 1].expandtabs(8))
            print(f"{args.model}:{exc.line}:{exc.col}: {exc}\n{exc.source.expandtabs(8)}\n{' '*display_column}^", file=sys.stderr)
        else:
            print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else describe(report, args.constraints))
    return 1 if report["status"] == "inconsistent" else 0


if __name__ == "__main__":
    sys.exit(main())
