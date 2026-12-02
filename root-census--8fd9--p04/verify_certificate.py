"""Independent SymPy checker for one CLI result or a JSON Lines certificate archive."""
import argparse
import json
import sys
from pathlib import Path

import sympy as sp


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_record(record):
    x = sp.Symbol("x")
    require(isinstance(record, dict), "expected a certificate object")
    source = record["coeffs_desc"]
    require(source and all(type(c) is int for c in source), "expected integer coefficients")
    p = sp.Poly.from_list(source, x, domain=sp.QQ)
    a, b, width = map(sp.Rational, (record["a"], record["b"], record["width"]))
    require(not p.is_zero and a <= b and width > 0, "invalid polynomial or interval")
    result = record.get("exact", record)
    radical = p.sqf_part().monic()
    radical_coeffs = [sp.Rational(c) for c in result["radical_desc"]]
    require(radical.all_coeffs() == radical_coeffs, "wrong radical")
    groups = {m: f.monic() for f, m in p.sqf_list()[1]}

    def closed_count(f, low, high):
        if low == high:
            return int(f.eval(low) == 0)
        return 0 if f.degree() <= 0 else int(f.count_roots(low, high))

    chain = radical.sturm()

    def variations(q):
        signs = [sp.sign(f.eval(q)) for f in chain]
        nonzero = [v for v in signs if v]
        return sum(u != v for u, v in zip(nonzero, nonzero[1:]))

    require(all(type(result[key]) is int for key in ("distinct", "with_multiplicity")),
            "counts must be integers")
    rows = result["roots"]
    require(isinstance(rows, list), "expected an array of roots")
    total = closed_count(radical, a, b)
    require(total == len(rows) == result["distinct"], "incomplete root census")
    previous = None
    multiplicities = []
    for row in rows:
        require(all(type(row[key]) is int for key in ("vl", "vr")), "variations must be integers")
        lo, hi = map(sp.Rational, (row["left"], row["right"]))
        require(a <= lo <= hi <= b and hi - lo <= width, "wrong interval bounds")
        if previous is not None:
            require(previous <= lo and not (previous == lo == hi), "overlapping root intervals")
        previous = hi
        m = row["multiplicity"]
        require(type(m) is int and m in groups, "unknown multiplicity")
        factor = groups[m]
        supplied = [sp.Rational(c) for c in row["factor_desc"]]
        require(supplied == factor.all_coeffs(), "wrong square-free factor")
        require((variations(lo), variations(hi)) == (row["vl"], row["vr"]), "wrong variations")
        if lo == hi:
            require(row["kind"] == "point" and factor.eval(hi) == 0, "invalid point root")
        else:
            require(row["kind"] == "(left,right]", "incorrect interval convention")
            for f in (radical, factor):
                require(closed_count(f, lo, hi) - int(f.eval(lo) == 0) == 1,
                        "interval does not isolate a unique root of its factor")
        multiplicities.append(m)
    require(sum(multiplicities) == result["with_multiplicity"], "wrong total multiplicity")
    return len(rows)


def load_records(contents):
    try:
        return [json.loads(contents)]
    except json.JSONDecodeError:
        return [json.loads(line) for line in contents.splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="使用 SymPy 独立复核 CLI JSON 或逐行证书。")
    parser.add_argument("file", nargs="?", type=Path, help="省略时读取标准输入")
    args = parser.parse_args()
    try:
        contents = args.file.read_text() if args.file else sys.stdin.read()
        records = load_records(contents)
        require(records, "empty certificate stream")
        roots = sum(verify_record(r) for r in records)
    except (KeyError, TypeError, ValueError, ZeroDivisionError, sp.PolynomialError) as error:
        parser.exit(1, f"验证失败：{error}\n")
    print(f"verified {len(records)} certificates, {roots} distinct root locations")


if __name__ == "__main__":
    main()
