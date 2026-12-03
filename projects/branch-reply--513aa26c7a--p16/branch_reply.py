"""Command-line entry for comparison, proof checking and stepwise inspection."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from lts import Invalid, load_graph, read_json, show
from solve import compare
from verify import verify


def save(path, text):
    dest = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                     prefix=".branch-reply-", delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(text)
            tmp.flush()
            tmp.close()
            os.replace(name, dest)
        finally:
            Path(name).unlink(missing_ok=True)


def pair_name(left, right, pair):
    return f"({show(left.states[pair[0]])}, {show(right.states[pair[1]])})"


def inspect(left, right, cert, choices, pair):
    if cert["equivalent"]:
        if choices:
            raise Invalid("--choose 仅用于失败证书")
        relation = {tuple(p) for p in cert["relation"]}
        current = tuple(pair) if pair else (left.initial, right.initial)
        if current not in relation:
            raise Invalid("所选状态对未在闭合关系中")
        print("强互模拟成立。最大关系中共有", len(relation), "对状态。")
        print("当前状态对", pair_name(left, right, current))
        x, y = current
        for side, graph, attack_from, other, defense_from in (
            ("左", left, x, right, y), ("右", right, y, left, x)
        ):
            for attack in graph.out[attack_from]:
                answers = []
                for defense in other.matches[defense_from].get(attack.label, ()):
                    ends = ((attack.target, defense.target) if side == "左"
                            else (defense.target, attack.target))
                    if ends in relation:
                        answers.append(pair_name(left, right, ends))
                print(f"  {side}方 #{attack.row} {show(graph.rows[attack.row][1])}"
                      f" → {show(graph.states[attack.target])}；可闭合至 " + "、".join(answers))
        if not left.out[x] and not right.out[y]:
            print("  双方均无出边，逐动作义务已满足。")
        return
    if pair:
        raise Invalid("--pair 仅用于成功证书")
    nodes = cert["nodes"]
    i = 0
    for step in range(len(choices) + 1):
        node = nodes[i]
        a_left = node["side"] == "left"
        graph, other = (left, right) if a_left else (right, left)
        _, label, target = graph.rows[node["edge"]]
        print(f"结点 {i} · 第 {node['round']} 轮 · {pair_name(left, right, node['pair'])}")
        side = "左" if a_left else "右"
        print(f"  {side}方 #{node['edge']} {show(label)} → {show(target)}")
        replies = node["responses"]
        for number, reply in enumerate(replies, 1):
            dest = other.rows[reply["edge"]][2]
            child = reply["node"]
            print(f"  [{number}] 应答 #{reply['edge']} → {show(dest)}"
                  f"；结点 {child}，第 {nodes[child]['round']} 轮")
        if not replies:
            print("  对方没有同标号出边。")
        if step < len(choices):
            choice = choices[step]
            if not 1 <= choice <= len(replies):
                raise Invalid(f"结点 {i} 无第 {choice} 个应答")
            i = replies[choice - 1]["node"]


def main():
    parser = argparse.ArgumentParser(description="比较有限标号迁移系统的强互模拟关系")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd, description in (("compare", "求解并导出证书"), ("check", "独立复验证书"),
                             ("walk", "查看一次攻击及其所有合法应答")):
        child = sub.add_parser(cmd, help=description)
        child.add_argument("left")
        child.add_argument("right")
        if cmd == "compare":
            child.add_argument("-o", "--output", help="证书路径，默认输出至 stdout")
        else:
            child.add_argument("certificate")
        if cmd == "walk":
            group = child.add_mutually_exclusive_group()
            group.add_argument("--choose", nargs="+", type=int, default=[], help="从根开始的应答序号（从 1 起）")
            group.add_argument("--pair", nargs=2, type=int, help="成功证书中的左右状态索引（从 0 起）")
    args = parser.parse_args()
    try:
        left, right = load_graph(args.left), load_graph(args.right)
        if args.command == "compare":
            cert = compare(left, right)
            result = json.dumps(cert, indent=2) + "\n"
            if args.output:
                if Path(args.output).resolve() in (Path(args.left).resolve(), Path(args.right).resolve()):
                    raise Invalid("输出路径与图输入相同")
                save(args.output, result)
                print("强互模拟" + ("成立" if cert["equivalent"] else "失败") + "。证书已写入", args.output)
            else:
                sys.stdout.write(result)
        else:
            cert, _ = read_json(args.certificate)
            verify(left, right, cert)
            if args.command == "walk":
                inspect(left, right, cert, args.choose, args.pair)
            else:
                print("证书有效。强互模拟" + ("成立。" if cert["equivalent"] else "失败。"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
