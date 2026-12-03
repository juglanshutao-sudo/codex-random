#!/usr/bin/env python3
"""Construct and replay pairs of finite lifts that witness a precision bound."""
import argparse
import json

import series


def lift_case(op, f, g, degree, f_tail, g_tail):
    lifted = {"operation": op, "precision": degree + 1}
    for name, original, tail in (("f", f, f_tail), ("g", g, g_tail)):
        if original:
            lifted[name] = {"precision": len(original) + 1,
                            "coefficients": series.canonical(original) + [str(tail)]}
    return lifted


def make(spec):
    op, f, g, _, degree = series.parse_case(spec)
    # A and B must keep the original coefficients. Each newly revealed term can be 0 or 1.
    choices = [(0, 0), (1, 0)]
    if g:
        choices.extend([(0, 1), (1, 1)])
    extensions = []
    prefix = None
    for f_tail, g_tail in choices:
        case = lift_case(op, f, g, degree, f_tail, g_tail)
        values = series.solve(case)["coefficients"]
        if not extensions:
            prefix = values[:-1]
        elif values[:-1] != prefix:
            raise series.Invalid("an extension disagrees below the computed precision bound")
        elif values[-1] == extensions[0]["next_coefficient"]:
            continue
        extensions.append({"case": case, "next_coefficient": values[-1]})
        if len(extensions) == 2:
            return {"operation": op, "first_unknown_degree": degree,
                    "common_prefix": prefix, "extensions": extensions}
    raise series.Invalid("could not witness the computed precision bound")


def verify(spec, witness):
    op, f, g, _, degree = series.parse_case(spec)
    series.keys(witness, ("operation", "first_unknown_degree", "common_prefix", "extensions"))
    if witness["operation"] != op or type(witness["first_unknown_degree"]) is not int or witness["first_unknown_degree"] != degree:
        raise series.Invalid("witness operation or precision differs from the original case")
    original = series.solve(dict(spec, precision=degree))["coefficients"]
    if witness["common_prefix"] != original:
        raise series.Invalid("common prefix differs from the original case")
    extensions = witness["extensions"]
    if not isinstance(extensions, list) or len(extensions) != 2:
        raise series.Invalid("witness must contain exactly two extensions")
    for i, item in enumerate(extensions, start=1):
        series.keys(item, ("case", "next_coefficient"))
        candidate = item["case"]
        new_op, new_f, new_g, precision, _ = series.parse_case(candidate)
        if new_op != op or precision != degree+1:
            raise series.Invalid(f"extension {i}: wrong operation or output precision")
        inputs = [(f, new_f), (g, new_g)] if g else [(f, new_f)]
        for old, new in inputs:
            if len(new) != len(old)+1 or new[:-1] != old:
                raise series.Invalid(f"extension {i}: input does not extend the original by one term")
        values = series.solve(candidate)["coefficients"]
        if values[:-1] != original or values[-1] != item["next_coefficient"]:
            raise series.Invalid(f"extension {i}: claimed coefficients differ from recomputation")
    if extensions[0]["next_coefficient"] == extensions[1]["next_coefficient"]:
        raise series.Invalid("the extensions do not differ at the first unknown degree")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("--json", action="store_true", help="emit both complete, editable extensions")
    parser.add_argument("--verify", metavar="FILE", help="replay a precision witness against its case")
    args = parser.parse_args()
    try:
        spec = series.read(args.case)
        if args.verify:
            verify(spec, series.read(args.verify))
            print("通过：两个延拓均保留原始输入，共同前缀及首个分歧系数已重算。")
            return
        proof = make(spec)
        if args.json:
            print(json.dumps(proof, ensure_ascii=False, indent=2))
            return
        degree = proof["first_unknown_degree"]
        print("共同前缀 =", series.polynomial(proof["common_prefix"], degree))
        for label, item in zip(("A", "B"), proof["extensions"]):
            case = item["case"]
            tails = [f"[x^{case[k]['precision']-1}]{k} = {case[k]['coefficients'][-1]}"
                     for k in ("f", "g") if k in case]
            print(f"延拓 {label}  {', '.join(tails)}  →  [x^{degree}]结果 = {item['next_coefficient']}")
        print(f"精度界为 O(x^{degree})，原输入允许上述两种结果。")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"错误: {exc}\n")


if __name__ == "__main__":
    main()
