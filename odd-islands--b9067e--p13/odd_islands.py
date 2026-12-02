"""Offline CLI for organizers and independent certificate recipients."""
import argparse
import json
import sys

from checker import verify
from graphio import InputError, parse_graph, read_json


def explain(graph, cert, proof):
    def joined(items):
        return "、".join(items) or "无"
    print(f"最多可组成 {proof['pairs']} 对，共 {len(graph)} 人。")
    for a, b in cert["matching"]:
        print(f"  {a} ↔ {b}")
    print("本次未配对：" + joined(cert["unmatched"]))
    print("证明用的障碍集 X：" + joined(cert["barrier"]))
    for part in cert["components"]:
        label = "奇数" if part["parity"] == "odd" else "偶数"
        print(f"  {label}组（{len(part['vertices'])}）：{joined(part['vertices'])}")
    print(f"暂从图上拿开 X 后，有 {proof['odd_components']} 个奇数组；每组内部配对至少余 1 人。")
    print(f"X 中的 {len(cert['barrier'])} 人至多各接应 1 组，因此至少有 "
          f"{proof['unmatched_count']} 人落单。这份名单恰好达到该上界，共 {proof['pairs']} 对。")


def main():
    parser = argparse.ArgumentParser(description="一般图最大配对和可复验证书")
    subs = parser.add_subparsers(dest="action", required=True)
    for action, help_text in [("solve", "求解，输出 JSON 证书"), ("verify", "复验证书，输出 JSON 结果"),
                              ("explain", "复验证书，输出中文说明")]:
        sub = subs.add_parser(action, help=help_text)
        sub.add_argument("graph", help="输入图 JSON")
        if action != "solve":
            sub.add_argument("certificate", help="配对证书 JSON")
    args = parser.parse_args()
    try:
        graph = parse_graph(read_json(args.graph))
        if args.action == "solve":
            from matching import solve
            cert = solve(graph)
        else:
            cert = read_json(args.certificate)
        proof = verify(graph, cert)
        if args.action == "explain":
            explain(graph, cert, proof)
        else:
            print(json.dumps(cert if args.action == "solve" else proof, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"输入或证书错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
