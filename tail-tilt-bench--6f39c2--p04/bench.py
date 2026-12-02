#!/usr/bin/env python3
"""Compare equal-budget Poisson-binomial tail estimates with a PMF oracle."""
import argparse
import gzip
import json
import os
import sys
import tempfile
from decimal import Decimal as D, localcontext
from pathlib import Path

from model import describe

DEMO = Path(__file__).with_name("fixtures")/"demo.json"


def integer(value, field, lo=None, hi=None):
    if type(value) != int or (lo is not None and value < lo) or (hi is not None and value > hi):
        raise ValueError(f"{field}: expected integer in [{lo}, {hi}]")
    return value


def fields(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected.split()):
        raise ValueError(f"expected object fields: {expected}")


def validate(spec, optimal=False):
    fields(spec, "budget repeats seed cases")
    integer(spec["budget"], "budget", 1, 1000000)
    integer(spec["repeats"], "repeats", 2, 10000)
    integer(spec["seed"], "seed")
    if not isinstance(spec["cases"],list) or not spec["cases"]:
        raise ValueError("cases: expected nonempty list")
    names, precision, total = set(), 64, 0
    for case in spec["cases"]:
        fields(case,"name probabilities thresholds")
        name = case["name"]
        if not isinstance(name,str) or not name.isprintable() or not name.strip() or name in names:
            raise ValueError("case names must be printable, nonempty and unique")
        names.add(name)
        p = case["probabilities"]
        if not isinstance(p,list) or len(p)>256:
            raise ValueError("probabilities: expected list with 0..256 entries")
        for i,x in enumerate(p):
            if type(x) not in (D,int) or not D(x).is_finite() or not 0 <= x <= 1:
                raise ValueError("probability must be a finite JSON number in [0,1]")
            if not (-256 <= D(x).as_tuple().exponent <= 256):
                raise ValueError("probability decimal exponent must be in [-256,256]")
            p[i] = D(x)
            precision = max(precision, 4*max(0,-p[i].as_tuple().exponent)+32)
        ks = case["thresholds"]
        if not isinstance(ks,list) or not ks:
            raise ValueError("thresholds: expected nonempty list")
        for k in ks:
            integer(k,"threshold")
        if len(set(ks))!=len(ks):
            raise ValueError("thresholds must be distinct")
        total += (4+int(optimal))*len(ks)*max(1,len(p))*spec["budget"]*spec["repeats"]
    if total > 250000000:
        raise ValueError("job exceeds 250 million Bernoulli draws; split cases or reduce budget")
    return precision


def evaluate(spec, optimal=False):
    precision = validate(spec, optimal)
    with localcontext() as ctx:
        ctx.prec = precision
        ctx.Emin, ctx.Emax = -999999999, 999999999
        conditions = [describe(c["probabilities"], k, spec["budget"], spec["repeats"],
                               spec["seed"], c["name"], optimal) for c in spec["cases"] for k in c["thresholds"]]
    return dict(schema=2, optimal=optimal, budget=spec["budget"], repeats=spec["repeats"], seed=spec["seed"],
                conditions=conditions,
                eligible=sum(c["in_band"] for c in conditions),
                passed=sum(c["passes"] is True for c in conditions))


def table(report):
    def show(x):
        return "—" if x is None else ("0" if x==0 else format(x, ".4g"))
    print("case k P(S>=k) arm   theory_RSE  observed_bias/P  zero_batch_rate  SD/theory_SE")
    for c in report["conditions"]:
        for arm,m in c["methods"].items():
            print(c["name"],c["threshold"],show(c["exact_tail"]),arm,
                  *(show(m[f]) for f in ("theory_rse","relative_bias","observed_zero","sd_over_theory")))
    if report["optimal"]:
        print("case k matched_theta optimal_theta fractional_SE_reduction")
        for c in report["conditions"]:
            def theta(arm):
                x = c["methods"][arm]["theta"]
                return x if isinstance(x,str) else show(x)
            print(c["name"], c["threshold"], theta("matched"), theta("optimal"),
                  show(c["optimal_se_reduction"]))
    print(f"matched/plain theoretical SE ≤ 1/4 in {report['passed']}/{report['eligible']} in-band conditions")


def write_report(target, report):
    # Decimal fields travel as strings, including magnitudes below binary64 range.
    def number(x):
        if isinstance(x,D):
            return "0" if x==0 else str(x)
        raise TypeError(type(x).__name__)
    data = (json.dumps(report,default=number,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    if target.suffix==".gz":
        data = gzip.compress(data,mtime=0)
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as handle:
        temp = handle.name
    try:
        Path(temp).write_bytes(data)
        os.replace(temp,target)
    finally:
        Path(temp).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",nargs="?",type=Path,default=DEMO,help="experiment JSON (default: bundled demo)")
    parser.add_argument("--optimal", action="store_true",help="also minimize exact second moment over the same tilt family")
    parser.add_argument("--report",type=Path,help="write full JSON, compressed when filename ends in .gz")
    args = parser.parse_args()
    try:
        if args.report and args.input.resolve()==args.report.resolve():
            raise ValueError("input and report must use distinct files")
        raw = args.input.read_text(encoding="utf-8")
        spec = json.loads(raw,parse_float=D)
        result = evaluate(spec, args.optimal)
        result["input_json"] = raw
        if args.report:
            write_report(args.report,result)
        table(result)
    except (OSError,ValueError,UnicodeError,ArithmeticError) as exc:
        parser.exit(2,f"error: {exc}\n")


if __name__=="__main__":
    main()
