"""Command-line entry point for 方格素因子."""
import argparse
import json


def label(z):
    a, b = z
    if b == 0:
        return str(a).replace("-", "−")
    im = "i" if abs(b) == 1 else f"{abs(b)}i"
    if a == 0:
        return ("−" if b < 0 else "") + im
    real = str(a).replace("-", "−")
    return f"{real}{'−' if b < 0 else '+'}{im}"


def power(text, e):
    return text if e == 1 else f"{text}^{e}"


def display_split(row, z, exponents):
    from factor import exact_quotient, multiply, norm, rotation
    p, t = row["p"], row["sqrt_minus_one"]
    print(f"  {p} 分裂    {t}² ≡ −1 (mod {p})")
    a, b = (p, 0), (t, 1)
    for q in row["euclid_quotients"]:
        product = multiply(q, b)
        r = (a[0]-product[0], a[1]-product[1])
        print(f"    {label(a)} = ({label(q)}) × ({label(b)}) + ({label(r)})"
              f"    N(r)={norm(r)} < N(B)={norm(b)}")
        a, b = b, r
    print(f"    最后非零余数 {label(a)}，{p} = {abs(a[0])}² + {abs(a[1])}²")
    for branch, raw in (("余数", a), ("共轭", (a[0], -a[1]))):
        unit, g = rotation(raw)
        exponent = exponents.get(g, 0)
        if exponent:
            q = exact_quotient(z, g)
            decision = f"整除 {label(z)}，商 {label(q)}，重数 {exponent}"
        else:
            u, v = multiply(z, (g[0], -g[1]))
            decision = f"商的两项分子模 {p} 为 ({u % p}, {v % p})，不整除"
        print(f"    {branch} ({label(raw)}) × ({label(unit)}) → {label(g)}    {decision}")


def display(doc):
    factors = doc["factors"]
    terms = [label(doc["unit"])]
    terms.extend(power(f"({label(f['prime'])})", f["exponent"]) for f in factors)
    print(f"{label(doc['input'])} = {' × '.join(terms)}")
    rational = doc["rational"]
    terms = [power(str(f["p"]), f["exponent"]) for f in rational]
    print(f"范数 {doc['norm']} = {' × '.join(terms) if terms else '1'}")
    exponents = {tuple(row["prime"]): row["exponent"] for row in factors}
    for row in rational:
        p = row["p"]
        if p == 2:
            print("  2 分歧    2 = −i × (1+i)^2")
        elif p % 4 == 3:
            print(f"  {p} 惰性    实轴素因子，范数 {p*p}")
        else:
            display_split(row, doc["input"], exponents)
    print("整除链")
    current = doc["input"]
    for row in factors:
        for q in row["quotients"]:
            print(f"  {label(current)} = ({label(row['prime'])}) × ({label(q)})")
            current = q
    print(f"  剩余单位 {label(current)}")


def main():
    parser = argparse.ArgumentParser(description="方格素因子 · 高斯整数分解与证书核验")
    subs = parser.add_subparsers(dest="command", required=True)
    factor_cli = subs.add_parser("factor", help="分解 a+bi")
    factor_cli.add_argument("a", type=int)
    factor_cli.add_argument("b", type=int)
    factor_cli.add_argument("--json", action="store_true", help="输出完整 JSON 证书")
    squares_cli = subs.add_parser("squares", help="枚举指定范数的全部无序非负平方和")
    squares_cli.add_argument("n", type=int)
    squares_cli.add_argument("--json", action="store_true", help="输出结果、阻碍素数与格点总数")
    verify_cli = subs.add_parser("verify", help="独立重放并核验证书")
    verify_cli.add_argument("file", help="JSON 路径或 -（标准输入）")
    verify_cli.add_argument("--expect", type=int, nargs=2, metavar=("A", "B"))
    args = parser.parse_args()
    try:
        if args.command == "verify":
            from verify import report
            report(args.file, args.expect)
        elif args.command == "squares":
            from squares import display_squares, representations
            result = representations(args.n)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                display_squares(result)
        else:
            from factor import factor
            doc = factor(args.a, args.b)
            if args.json:
                print(json.dumps(doc, ensure_ascii=False, indent=2))
            else:
                display(doc)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"错误  {exc}\n")


if __name__ == "__main__":
    main()
