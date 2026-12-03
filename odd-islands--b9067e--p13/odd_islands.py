"""Offline CLI for organizers and independent certificate recipients."""
import argparse
import json
import sys

from checker import COVER_FORMAT, verify, verify_cover
from graphio import InputError, parse_graph, read_json


def roster(items):
    """A single-line, reversible roster; named people can contain delimiters."""
    rendered = json.dumps(list(items), ensure_ascii=False)
    return rendered.replace(chr(0x2028), r"\u2028").replace(chr(0x2029), r"\u2029")


def explain(graph, cert, proof):
    print(f"最多可组成 {proof['pairs']} 对，共 {len(graph)} 人。")
    for a, b in cert["matching"]:
        print(f"  配对：{roster([a, b])}")
    print("本次未配对：" + roster(cert["unmatched"]))
    print("证明用的障碍集 X：" + roster(cert["barrier"]))
    for part in cert["components"]:
        label = "奇数" if part["parity"] == "odd" else "偶数"
        print(f"  {label}组（{len(part['vertices'])}）：{roster(part['vertices'])}")
    print(f"暂从图上拿开 X 后，有 {proof['odd_components']} 个奇数组；每组内部配对至少余 1 人。")
    print(f"X 中的 {len(cert['barrier'])} 人至多各接应 1 组，因此至少有 "
          f"{proof['unmatched_count']} 人落单。这份名单恰好达到该上界，共 {proof['pairs']} 对。")


def cover(graph, cert, person):
    verify(graph, cert)
    if person not in graph:
        raise InputError("查询者未登记在 vertices")
    outcome = "covered" if graph[person] else "isolated"
    if outcome == "covered" and person in cert["unmatched"]:
        # A maximum matching leaves no adjacent pair of free vertices.
        # Reassign one matched neighbor to the inquirer, preserving the size.
        neighbor = min(graph[person])
        pairs = list(cert["matching"])
        for i, (a, b) in enumerate(pairs):
            if neighbor == a or neighbor == b:
                displaced = b if neighbor == a else a
                pairs[i] = sorted([neighbor, person])
                break
        free = (set(cert["unmatched"]) - {person}) | {displaced}
        cert = {**cert, "matching": sorted(pairs), "unmatched": sorted(free)}
    return {"format": COVER_FORMAT, "person": person, "outcome": outcome, "certificate": cert}


def main():
    parser = argparse.ArgumentParser(description="一般图最大配对和可复验证书")
    subs = parser.add_subparsers(dest="action", required=True)
    for action, help_text in [("solve", "求解，输出 JSON 证书"), ("verify", "复验证书，输出 JSON 结果"),
                              ("explain", "复验证书，输出中文说明"),
                              ("cover", "查询某人能否参加最优配对，输出个人证书"),
                              ("verify-cover", "复验指定姓名的个人证书")]:
        sub = subs.add_parser(action, help=help_text)
        sub.add_argument("graph", help="输入图 JSON")
        if action != "solve":
            sub.add_argument("certificate", help="个人证书 JSON" if action == "verify-cover" else "配对证书 JSON")
        if action in ("cover", "verify-cover"):
            sub.add_argument("person", help="vertices 中的原样姓名")
    args = parser.parse_args()
    try:
        graph = parse_graph(read_json(args.graph))
        if args.action == "solve":
            from matching import solve
            result = solve(graph)
            verify(graph, result)
        else:
            cert = read_json(args.certificate)
            if args.action == "cover":
                result = cover(graph, cert, args.person)
                verify_cover(graph, result, args.person)
            elif args.action == "verify-cover":
                result = verify_cover(graph, cert, args.person)
            else:
                result = verify(graph, cert)
                if args.action == "explain":
                    explain(graph, cert, result)
                    return 0
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"输入或证书错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
