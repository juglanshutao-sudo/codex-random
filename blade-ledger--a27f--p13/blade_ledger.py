"""Blade Ledger: exact Clifford algebra worksheets in an orthogonal basis."""
import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path
from matrix_oracle import ExteriorAction

BLADE = r"e[1-9][0-9]*(?:\s*\^\s*e[1-9][0-9]*)*"
NUMBER = r"[0-9]+(?:/[0-9]+)?"
TERM = re.compile(rf"\s*(?P<sign>[+-]?)\s*(?:(?P<number>{NUMBER})(?:\s*\*\s*(?P<scaled>{BLADE}))?|(?P<unit>{BLADE}))")
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
ARITY = {"gp":2, "wedge":2, "reverse":1}


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()
        mask ^= bit


def blade_name(mask):
    return "^".join(f"e{i}" for i in indices(mask)) or "1"


def ordered(values):
    return sorted(values, key=lambda k: (k.bit_count(), tuple(indices(k))))


def render(values):
    parts = []
    for mask in ordered(values):
        coefficient = values[mask]
        magnitude = abs(coefficient)
        term = str(magnitude)
        if mask:
            term = (term + "*" if magnitude != 1 else "") + blade_name(mask)
        sign = (" - " if coefficient < 0 else " + ") if parts else ("-" if coefficient < 0 else "")
        parts.append(sign + term)
    return "".join(parts) or "0"


def balance_report(balances):
    return {blade_name(k): {"positive": str(p), "negative": str(n), "net": str(p+n)}
            for k, (p,n) in balances.items()}


def parse_expression(expression, dimension, trace):
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("value must be a nonempty expression")
    expression = expression.rstrip()
    pos = 0
    values = {}
    input_terms = []
    balances = {}
    while pos < len(expression):
        match = TERM.match(expression, pos)
        if not match or (pos and not match["sign"]):
            raise ValueError(f"expected a signed term at column {pos+1}")
        factor = Fraction(match["number"] or 1)
        if match["sign"] == "-":
            factor = -factor
        word = [int(n) for n in re.findall(r"[0-9]+", match["scaled"] or match["unit"] or "")]
        if word and (word[-1] > dimension or word != sorted(set(word))):
            raise ValueError("basis indices must be strictly increasing and within the signature")
        mask = sum(1 << (i-1) for i in word)
        values[mask] = values.get(mask, 0) + factor
        if trace:
            column = pos + len(match[0]) - len(match[0].lstrip()) + 1
            input_terms.append({"column": column, "source": match[0].strip(),
                                "target": blade_name(mask), "contribution": str(factor)})
            sides = balances.setdefault(mask, [0,0])
            sides[factor < 0] += factor
        pos = match.end()
    return {mask: coeff for mask, coeff in values.items() if coeff}, input_terms, balance_report(balances)


def operate(method, left, right, metric, trace):
    output = {}
    balances = {}
    ledger = []
    for a, ca in left.items():
        for b, cb in (right.items() if method != "reverse" else [(0,1)]):
            shared = a & b
            metric_terms = []
            if method == "reverse":
                grade = a.bit_count()
                swaps = grade * (grade-1) // 2
            else:
                swaps = sum((b & ((1 << (i-1))-1)).bit_count() for i in indices(a))
            factor = (-1)**swaps
            if method == "wedge" and shared:
                factor = 0
            if method == "gp":
                for i in indices(shared):
                    factor *= metric[i-1]
                    if trace:
                        metric_terms.append([i,metric[i-1]])
            target = a ^ b
            contribution = ca * cb * factor
            if contribution:
                output[target] = output.get(target, 0) + contribution
            if trace:
                annihilated = bool(method == "wedge" and shared) or any(v == 0 for _,v in metric_terms)
                term = {"left": blade_name(a), "left_coefficient": str(ca), "swaps": swaps,
                        "metric": metric_terms, "overlap": list(indices(shared)),
                        "target": None if annihilated else blade_name(target), "contribution": str(contribution)}
                if method != "reverse":
                    term.update(right=blade_name(b), right_coefficient=str(cb))
                ledger.append(term)
                if contribution:
                    sides = balances.setdefault(target, [0,0])
                    sides[contribution < 0] += contribution
    return {k:v for k,v in output.items() if v}, ledger, balance_report(balances)


def oracle_form(values):
    return {tuple(indices(mask)): v for mask,v in values.items()}


def run(sheet, trace=False, verify=False):
    if not isinstance(sheet, dict) or set(sheet) != {"signature","steps"}:
        raise ValueError("worksheet requires signature and steps")
    metric, steps = sheet["signature"], sheet["steps"]
    if not isinstance(metric,list) or any(type(x) is not int or x not in (-1,0,1) for x in metric):
        raise ValueError("signature must list diagonal entries -1, 0 or 1")
    if not isinstance(steps,list) or not steps:
        raise ValueError("steps must be a nonempty array")
    oracle = ExteriorAction(metric) if verify else None
    namespace = {}
    rows = []
    for index, step in enumerate(steps,1):
        try:
            if not isinstance(step,dict):
                raise ValueError("step must be an object")
            name = step.get("id")
            if not isinstance(name,str) or not IDENTIFIER.fullmatch(name) or name in namespace:
                raise ValueError("id must be a unique identifier")
            row = {"id": name}
            if set(step) == {"id","value"}:
                result, input_terms, balances = parse_expression(step["value"], len(metric), trace)
                if trace:
                    row.update(input_terms=input_terms, balances=balances)
                row["value"] = step["value"]
            else:
                method, args = step.get("op"), step.get("args")
                if (set(step) != {"id","op","args"} or not isinstance(method,str) or method not in ARITY
                        or not isinstance(args,list) or len(args) != ARITY[method]):
                    raise ValueError("use gp/wedge with two args or reverse with one arg")
                if not all(isinstance(arg,str) and arg in namespace for arg in args):
                    raise ValueError("args must refer to earlier named steps")
                left = namespace[args[0]]
                right = namespace[args[1]] if len(args) == 2 else None
                result, ledger, totals = operate(method,left,right,metric,trace)
                row.update(op=method, args=args)
                if trace:
                    row.update(ledger=ledger, balances=totals)
                if oracle:
                    other = oracle.evaluate(method, oracle_form(left), oracle_form(right or {}))
                    if other != oracle_form(result):
                        raise ArithmeticError(f"matrix disagreement at {name}")
                    row["verified"] = True
            row["result"] = render(result)
            grades = sorted({mask.bit_count() for mask in result})
            row["grades"] = {str(g): render({k:v for k,v in result.items() if k.bit_count() == g}) for g in grades}
            rows.append(row)
            namespace[name] = result
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"step {index}: {exc}") from exc
    report = {"signature": metric, "steps": rows}
    if oracle:
        report["matrix_check"] = {"dimension": len(metric), "generator_columns": len(oracle.columns)}
    return report


def display(report):
    print("signature", report["signature"])
    for row in report["steps"]:
        print(f'{row["id"]} = {row["result"]}' + ("  [matrix checked]" if row.get("verified") else ""))
        for entry in row.get("input_terms", []):
            print(f'  column {entry["column"]}: {entry["source"]} -> {entry["contribution"]} ({entry["target"]})')
        for term in row.get("ledger",[]):
            source = f'{term["left_coefficient"]}({term["left"]})'
            if "right" in term:
                source += f' × {term["right_coefficient"]}({term["right"]})'
            metrics = " ".join(f'g{i}={v}' for i,v in term["metric"])
            if row["op"] == "wedge" and term["overlap"]:
                metrics = "repeated wedge index " + ",".join(map(str,term["overlap"]))
            print(f'  {source}: swaps={term["swaps"]} {metrics} -> {term["contribution"]} ({term["target"] or "annihilated"})')
        for blade, balance in row.get("balances",{}).items():
            if balance["positive"] != "0" and balance["negative"] != "0":
                print(f'  {blade}: {balance["positive"]} + ({balance["negative"]}) = {balance["net"]}')


def unique_fields(pairs):
    data = {}
    for name, value in pairs:
        if name in data:
            raise ValueError(f"duplicate JSON field {name!r}")
        data[name] = value
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worksheet",help="input JSON path, or - for standard input")
    parser.add_argument("--trace",action="store_true",help="show pair contributions and coefficient balances")
    parser.add_argument("--verify",action="store_true",help="cross-check operations with exterior-action matrices")
    parser.add_argument("--json",action="store_true",help="write a machine-readable report")
    args = parser.parse_args(argv)
    try:
        data = sys.stdin.read() if args.worksheet == "-" else Path(args.worksheet).read_text(encoding="utf-8")
        report = run(json.loads(data, object_pairs_hook=unique_fields), args.trace, args.verify)
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.exit(2, f"blade-ledger: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        display(report)


if __name__ == "__main__":
    main()
