#!/usr/bin/env python3
"""Explore equalities between finite ground terms."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from syntax import parse
from replay import verify

def show_query(root, steps, equations, names):
    needed = set()
    pending = [root]
    while pending:
        i = pending.pop()
        if i in needed:
            continue
        needed.add(i)
        rule, *args = steps[i]
        if rule in ('sym', 'trans'):
            pending.extend(args)
        if rule == 'cong':
            pending.extend(args[2])
    for i in sorted(needed):
        a, b = equations[i]
        rule, *args = steps[i]
        if rule == "given":
            source = f"premise {args[0] + 1}"
        elif rule == "refl":
            source = "reflexivity"
        else:
            deps = args[-1] if rule == "cong" else args
            source = rule + " " + ", ".join(f"#{j}" for j in deps)
        print(f"  #{i}  {names[a]} = {names[b]}    ({source})")

def save(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as stream:
        temp = Path(stream.name)
        try:
            json.dump(data, stream, separators=(',', ':'))
            stream.write('\n')
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    query = sub.add_parser("solve", help="decide all questions in a worksheet")
    query.add_argument("worksheet", type=Path)
    query.add_argument("--certificate", type=Path, help="save independently replayable JSON")
    query.add_argument("--explain", action="store_true", help="display steps used by each query")
    query.add_argument("--classes", action="store_true", help="list the equivalence classes")
    check = sub.add_parser("verify", help="replay a saved certificate against the original worksheet")
    check.add_argument("worksheet", type=Path)
    check.add_argument("certificate", type=Path)
    model = sub.add_parser("model", help="inspect and evaluate the checked finite interpretation")
    model.add_argument("worksheet", type=Path)
    model.add_argument("certificate", type=Path)
    model.add_argument("--term", action="append", default=[], help="evaluate a ground term (repeatable)")
    opt = cli.parse_args()
    try:
        p = parse(opt.worksheet.read_text(encoding="utf-8"))
        if opt.command in ('verify', 'model'):
            cert = json.loads(opt.certificate.read_text(encoding="utf-8"))
            proved = verify(p, cert)
            if opt.command == 'model':
                from interpretation import FiniteModel
                model = FiniteModel(p, cert["classes"])
                results = [(term, model.evaluate(term)) for term in opt.term]
                print(model.describe())
                for term, value in results:
                    print(f"{term} = class {value}")
                return 0
            print(f"Verified {len(p.queries)} queries, {len(proved)} proof steps and the finite model.")
            return 0
        if opt.certificate and opt.certificate.resolve() == opt.worksheet.resolve():
            raise ValueError("choose a certificate path distinct from the worksheet")
        from solver import solve
        cert = solve(p)
        proved = verify(p, cert)
        names = p.names()
        for (a, b), root in zip(p.queries, cert['roots']):
            print(f"{'ENTAILED' if root is not None else 'NOT ENTAILED'}  {names[a]} = {names[b]}")
            if opt.explain and root is not None:
                show_query(root, cert["steps"], proved, names)
            if opt.explain and root is None:
                print(f"  separating model values: {cert['classes'][a]} and {cert['classes'][b]}")
        if opt.classes:
            groups = defaultdict(list)
            for i, representative in enumerate(cert["classes"]):
                groups[representative].append(names[i])
            for c, terms in groups.items():
                print(f"  class {c}: " + " = ".join(terms))
        if opt.certificate:
            save(opt.certificate, cert)
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"kiln: {exc}", file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())
