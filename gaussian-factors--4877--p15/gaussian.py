"""Command-line entry point for 方格素因子."""
import argparse
import json


def label(z):
    a, b = z
    if b == 0:
        return str(a)
    im = "i" if abs(b) == 1 else f"{abs(b)}i"
    if a == 0:
        return ("−" if b < 0 else "") + im
    return f"{a}{'−' if b < 0 else '+'}{im}"


def power(text, e):
    return text if e == 1 else f"{text}^{e}"


def display(doc):
    factors = doc["factors"]
    terms = [label(doc["unit"])]
    terms.extend(power(f"({label(f['prime'])})", f["exponent"]) for f in factors)
    print(f"{label(doc['input'])} = {' × '.join(terms)}")
    rational = doc["rational"]
    terms = [power(str(f["p"]), f["exponent"]) for f in rational]
    print(f"范数 {doc['norm']} = {' × '.join(terms) if terms else '1'}")
    for row in rational:
        p = row["p"]
        if p == 2:
            print("  2 分歧    2 = −i × (1+i)^2")
        elif p % 4 == 3:
            print(f"  {p} 惰性    实轴素因子，范数 {p*p}")
        else:
            t = row["sqrt_minus_one"]
            print(f"  {p} 分裂    {t}² ≡ −1 (mod {p})，由 gcd({p}, {t}+i) 构造")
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
    verify_cli = subs.add_parser("verify", help="独立重放并核验证书")
    verify_cli.add_argument("file", help="JSON 路径或 -（标准输入）")
    verify_cli.add_argument("--expect", type=int, nargs=2, metavar=("A", "B"))
    args = parser.parse_args()
    try:
        if args.command == "verify":
            from verify import report
            report(args.file, args.expect)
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
