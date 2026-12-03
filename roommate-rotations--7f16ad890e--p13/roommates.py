"""CLI for a one-pool stable roommates trace."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from audit import audit
from irving import solve
from profiles import validate
from oracle import blocking_pairs, enumerate_stable


def load(path):
    def unique(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"JSON 键重复 {key!r}")
            obj[key] = value
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def save(path, report):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
        scratch = Path(out.name)
        try:
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            scratch.unlink(missing_ok=True)
            raise
    try:
        scratch.replace(path)
    finally:
        scratch.unlink(missing_ok=True)


def render(report, limit=None):
    events = report["events"]
    if limit is not None and not 0 <= limit <= len(events):
        raise ValueError(f"步数须在 0 到 {len(events)} 之间")
    table = {p: row.copy() for p, row in report["profile"].items()}
    for number, event in enumerate(events[:limit], 1):
        kind = event["kind"]
        if kind == "offer":
            text = f"{event['sender']} 向 {event['receiver']} 提议"
            if event["displaced"] is not None:
                text += f"，替换 {event['displaced']}"
        elif kind == "rotation":
            hops = [f"{p}（{first} → {second}）" for p, first, second in event["cycle"]]
            text = "轮换 " + "、".join(hops)
            if event["tail"]:
                text += "；进入环前经过 " + "、".join(event["tail"])
        else:
            text = "第一阶段结束，所有提议均有人暂留"
        print(f"{number:3}  {text}")
        for a, b in event.get("deleted", []):
            table[a].remove(b)
            table[b].remove(a)
            print(f"       双向删除 {a} ↔ {b}")
    print("当前表")
    for p, row in table.items():
        print(f"  {p}  " + (" > ".join(row) or "∅"))
    if limit is None or limit == len(events):
        result = report["result"]
        if result["status"] == "stable":
            print("稳定配对  " + "，".join(f"{a} ↔ {b}" for a, b in result["pairs"]))
        else:
            print(f"无稳定配对  第 {result['phase']} 阶段空表：" + "、".join(result["empty"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="同伴轮换证明簿 · 严格完整偏好的 Irving 两阶段算法")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("solve", help="求解并输出删表过程")
    run.add_argument("profile", type=Path)
    run.add_argument("--save", type=Path, help="保存可复核轨迹 JSON")
    trace = sub.add_parser("replay", help="核对保存的确定性轨迹并还原指定步后的短表")
    trace.add_argument("trace", type=Path)
    trace.add_argument("--step", type=int, help="0 表示初始表")
    proof = sub.add_parser("audit", help="从外部原表逐条检查证书规则，解释某人的候选如何删去")
    proof.add_argument("profile", type=Path)
    proof.add_argument("trace", type=Path)
    proof.add_argument("--person", help="显示该成员每条删边的原始名次原因")
    for command, description in [("check", "扫描原始排名给出全部阻塞对"), ("enumerate", "穷举至多十人的所有完美配对")]:
        cmd = sub.add_parser(command, help=description)
        cmd.add_argument("profile", type=Path)
        if command == "check":
            cmd.add_argument("pairs", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "replay":
            saved = load(args.trace)
            if not isinstance(saved, dict) or "profile" not in saved:
                raise ValueError("轨迹缺少原始偏好")
            expected = solve(saved["profile"])
            if json.dumps(saved, sort_keys=True) != json.dumps(expected, sort_keys=True):
                raise ValueError("轨迹校验失败：记录和确定性重算不一致")
            render(saved, args.step)
            return 0
        profile = validate(load(args.profile))
        if args.cmd == "audit":
            summary = audit(profile, load(args.trace), args.person)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "solve":
            report = solve(profile)
            if args.save:
                if args.save.resolve() == args.profile.resolve():
                    raise ValueError("轨迹文件与输入偏好须使用不同路径")
                save(args.save, report)
            render(report)
            return 0
        if args.cmd == "check":
            blocks = blocking_pairs(profile, load(args.pairs))
            result = {"stable": not blocks, "blocking_pairs": blocks}
        else:
            result = enumerate_stable(profile)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if args.cmd == "check" and blocks else 0
    except (OSError, ValueError) as exc:
        print(f"输入或文件错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
