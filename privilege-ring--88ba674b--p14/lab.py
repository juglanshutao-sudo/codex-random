"""Teaching terminal for Dijkstra's token ring. Run python lab.py --help."""
import argparse
import json
import sys
from pathlib import Path

from replay import print_tape
from ring import analyze, trace


def integers(raw):
    try:
        return [int(x.strip()) for x in raw.split(",")]
    except ValueError as err:
        raise argparse.ArgumentTypeError("请用逗号分隔整数，例如 0,1,2,0") from err


def save(doc, path):
    if path:
        Path(path).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def play(start, k, moves, live):
    doc = trace(start, k, moves)
    if not live:
        print_tape(doc)
        return doc
    print("输入节点编号走一步，b 撤回，q 结束并保存。* 为当前可选节点。")
    while True:
        row = doc["frames"][-1]
        cells = [f"{i}={x}" + ("*" if i in row["enabled"] else "") for i, x in enumerate(row["state"])]
        print(f"#{len(doc['moves'])}  " + "  ".join(cells) + f"  | {row['tokens']} 令牌")
        try:
            command = input("调度 > ").strip()
        except EOFError:
            break
        if command == "q":
            break
        if command == "b":
            if doc["moves"]:
                doc["moves"].pop()
                doc["frames"].pop()
            continue
        try:
            node = int(command)
            added = trace(row["state"], k, [node])
        except ValueError:
            print("请输入已标 * 的节点编号，或 b / q。")
            continue
        doc["moves"].append(node)
        doc["frames"].append(added["frames"][1])
    return doc


def main():
    parser = argparse.ArgumentParser(description="令牌在哪里长回来 · 中央调度环实验")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("play", help="拨乱起点，逐步选择节点")
    p.add_argument("--state", required=True, type=integers, help="按节点 0 至 n−1 的计数器列表")
    p.add_argument("--k", required=True, type=int, help="每节点可取的值数")
    p.add_argument("--moves", default=[], type=integers, help="预先给定的一串节点编号")
    p.add_argument("--live", action="store_true", help="逐步选择节点或撤回")
    p.add_argument("--save", metavar="FILE", help="保存完整 JSON 轨迹")
    a = sub.add_parser("analyze", help="枚举所有起点和可执行边")
    a.add_argument("--n", required=True, type=int, help="节点总数")
    a.add_argument("--k", required=True, type=int, help="每节点可取的值数")
    a.add_argument("--from-state", type=integers, help="从给定初态比较最快与最慢调度，JSON 带回放轨迹")
    a.add_argument("--save", metavar="FILE", help="保存一个可独立回放的见证")
    a.add_argument("--json", action="store_true", help="输出完整机器可读报告")
    args = parser.parse_args()
    if args.cmd == "play":
        doc = play(args.state, args.k, args.moves, args.live)
        save(doc, args.save)
        return
    result = analyze(args.n, args.k, args.from_state)
    witness = result["witness"]
    save(witness, args.save)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(f"n={args.n}  K={args.k}  |  穷举 {result['states']} 个起点、{result['transitions']} 条单节点转移")
    print(f"合法 {result['legal_states']}，非法 {result['illegal_states']} · "
          f"合法转非法 {result['closure_violations']} 条 · 非法转非法 {result['illegal_to_illegal']} 条")
    if result["unbounded_starts"]:
        print(f"{result['unbounded_starts']} 个起点可无限拖延。重复下列 {len(witness['moves'])} 步可始终保留多枚令牌。")
    else:
        print(f"每种调度都将在至多 {result['worst_steps']} 步首次合法。以下轨迹取到此界。")
    print_tape(witness)
    comparison = result["selected"]
    if comparison:
        print("指定起点", comparison["start"])
        fastest = comparison["fastest"]
        print("最快首次合法", fastest["moves"] if fastest else "无合法出口")
        if comparison["worst_steps"] is None:
            print("可无限拖延；先走", comparison["prefix"]["moves"], "再一直重复", comparison["cycle"]["moves"])
        else:
            print("最慢首次合法", comparison["slowest"]["moves"], "共", comparison["worst_steps"], "步")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as err:
        print(f"无法完成 · {err}", file=sys.stderr)
        sys.exit(2)
