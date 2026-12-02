"""Offline command-line interface for the decomposition desk."""
import argparse
import json
from pathlib import Path
import sys

from desk import analyze, replay
from instance import inspect_instance, witness


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复 JSON 字段 {key}")
        result[key] = value
    return result


def read(path):
    if path == "-":
        raw = sys.stdin.buffer.read(4_000_001)
    else:
        with Path(path).open("rb") as f:
            raw = f.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("单个输入文件超过 4 MB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)


def group(xs):
    rendered = [x if x.isidentifier() else json.dumps(x, ensure_ascii=False) for x in xs]
    return "{" + ", ".join(rendered) + "}" if xs else "∅"


def summary(spec, r):
    ch, pr = r["chase"], r["preservation"]
    lines = [f"关系 {group(r['attributes'])}",
             "候选键  " + "、".join(group(k) for k in r["keys"]),
             f"无损连接  {'是' if ch['lossless'] else '否'}",
             f"依赖保持  {'是' if pr['preserved'] else '否'}", "", "属性闭包"]
    if not r["closures"]:
        lines.append("  未指定查询")
    for q in r["closures"]:
        trail = " → ".join(f"FD{s['fd']} 加入 {group(s['added'])}" for s in q["steps"])
        lines.append(f"  {group(q['seed'])}⁺ = {group(q['result'])}  {trail}")
    lines += ["", "多表 chase（行、FD 从 1 编号；各列的 0 为目标值）"]
    for i, part in enumerate(spec["parts"], 1):
        lines.append(f"  行 {i} {group(part)}  {ch['initial'][i-1]}")
    for step in ch["steps"]:
        lines.append(f"  FD{step['fd']} 行 {step['rows']} ⇒ 列 {step['column']} "
                     f"全列替换 {step['old']} → {step['new']}")
    if ch["lossless"]:
        lines.append(f"  行 {ch['witness_row']} 已全为 0")
    else:
        w = ch["counterexample"]
        lines += [f"  满足原 FD 的关系 {w['rows']}", f"  连接新添元组 {w['extra']}"]
    lines += ["", "逐条检查局部依赖"]
    for c in pr["checks"]:
        f = spec["fds"][c["fd"]-1]
        lines.append(f"  FD{c['fd']} {group(f['lhs'])} → {group(f['rhs'])}  "
                     + ("保持" if c["ok"] else f"缺少 {group(c['missing'])}"))
        for s in c["steps"]:
            via = ", ".join("FD" + str(t["fd"]) for t in s["derivation"])
            lines.append(f"    子表 {s['part']}  {group(s['seed'])} → {group(s['added'])}"
                         f"（完整 F 的推导为 {via}）")
        if c["witness"]:
            lines.append(f"    两行的各局部投影合法，全局违反此 FD：{c['witness']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="关系分解台 · 函数依赖与无损连接核查")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("analyze", help="分析分解并生成报告")
    scan.add_argument("spec")
    scan.add_argument("--json", action="store_true")
    check = commands.add_parser("replay", help="在原模式上重放并核对 JSON 报告")
    check.add_argument("spec")
    check.add_argument("report")
    inst = commands.add_parser("instance", help="投影并自然连接给定行，列出伪元组")
    inst.add_argument("spec")
    inst.add_argument("rows")
    member = commands.add_parser("witness", help="核对指定元组是否由局部投影拼接产生")
    member.add_argument("spec")
    member.add_argument("rows")
    member.add_argument("--tuple", dest="candidate", required=True, help="JSON 行数组")
    args = parser.parse_args()
    try:
        spec = read(args.spec)
        if args.command == "analyze":
            report = analyze(spec)
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else summary(spec, report))
        elif args.command == "replay":
            replay(spec, read(args.report))
            print("重放通过，合并步骤、饱和表与判定一致。")
        elif args.command == "witness":
            result = witness(spec, read(args.rows), json.loads(args.candidate))
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(inspect_instance(spec, read(args.rows)), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RecursionError) as e:
        print(f"输入或证书错误：{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
