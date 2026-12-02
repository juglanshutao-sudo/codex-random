"""差分合唱 ── 逐笔观察连接与分组计数。"""
import argparse
import csv
import json
import sys
from contextlib import nullcontext
from pathlib import Path

from check import Oracle
from delta import View
from records import from_csv, load, read_transaction, rows, save, tables


def encode(counter):
    return [[*key, weight] if isinstance(key, tuple) else [key, weight]
            for key, weight in sorted(counter.items())]


def show(label, data):
    print(f"  {label}")
    for *fields, weight in data:
        cells = " × ".join(json.dumps(s, ensure_ascii=False) for s in fields)
        print(f"    {weight:+d}  {cells}")
    if not data:
        print("    ∅")


def tracked_counts(view, match):
    key, left, right = match
    return (view.left.get(key, {}).get(left, 0), view.right.get(key, {}).get(right, 0))


def explanation(view, match, before, output):
    old_l, old_r = before
    new_l, new_r = tracked_counts(view, match)
    dl, dr = new_l-old_l, new_r-old_r
    terms = [dl*old_r, old_l*dr, dl*dr]
    published = output.get(tuple(match), 0)
    if sum(terms) != published:
        raise ArithmeticError("所选连接行与三项展开不符")
    return dict(row=match, old=[old_l, old_r], new=[new_l, new_r], terms=terms, published=published)


def emit(record, as_json):
    if as_json:
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
        return
    print(f"事务 {record['seq']}" + ("  [全量核对通过]" if record["verified"] else ""))
    show("连接差分", record["join_delta"])
    show("分组计数变化", record["group_delta"])
    if "explain" in record:
        ex = record["explain"]
        left, right, cross = ex["terms"]
        print(f"  追踪 {json.dumps(ex['row'], ensure_ascii=False)}")
        print(f"    左右重数 {ex['old']} → {ex['new']}")
        print(f"    dL×R {left:+d}   L×dR {right:+d}   dL×dR {cross:+d}   合计 {ex['published']:+d}")
    if "work" in record:
        w = record["work"]
        print(f"  配对乘法  增量 {w['pair_products']} 次   当前全量 {w['full_pairs']} 次，局部重建 {w['rebuilt_keys']} 个键")


def inspect(view, seq, as_json):
    data = dict(seq=seq, tables=tables(view), join=encode(view.join), groups=encode(view.by_left))
    if as_json:
        print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    else:
        print(f"序号 {seq} 的快照")
        show("左表", rows(view.left))
        show("右表", rows(view.right))
        show("连接重数", data["join"])
        show("各组总计", data["groups"])


def replay(args):
    if args.checkpoint:
        for source in (args.base, None if args.journal == "-" else Path(args.journal)):
            if source and args.checkpoint.resolve() == source.resolve():
                raise ValueError("快照输出不能覆盖 CSV 或事务日志")
    seq, view = load(args.resume) if args.resume else (0, from_csv(args.base) if args.base else View())
    if args.through is not None and args.through < seq:
        raise ValueError(f"目标早于起始序号 {seq}")
    oracle = Oracle(view) if args.verify else None
    if args.through != seq:
        source = nullcontext(sys.stdin) if args.journal == "-" else open(args.journal, encoding="utf-8")
        with source as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    changes = read_transaction(line, seq+1)
                    before = tracked_counts(view, args.explain) if args.explain else None
                    work = {} if args.work else None
                    joined, groups = view.commit(changes, work=work, adaptive=args.strategy == "auto")
                except ValueError as exc:
                    raise ValueError(f"{args.journal} 第 {line_no} 行：{exc}") from exc
                if oracle:
                    oracle.verify(changes, view, joined, groups)
                seq += 1
                report = dict(seq=seq, join_delta=encode(joined), group_delta=encode(groups),
                              verified=bool(oracle))
                if args.explain:
                    report["explain"] = explanation(view, args.explain, before, joined)
                if args.work:
                    report["work"] = work
                emit(report, args.json)
                sys.stdout.flush()
                if seq == args.through:
                    break
    if args.through is not None and seq < args.through:
        raise ValueError(f"日志只到 {seq}，无法抵达 {args.through}")
    if args.checkpoint:
        save(args.checkpoint, view, seq)
    if not args.json:
        print(f"已到序号 {seq}，连接共 {sum(view.join.values())} 份。")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="cmd", required=True)
    run = cmds.add_parser("replay", help="逐行回放 JSONL")
    run.add_argument("journal", help="JSONL 路径，或 - 从标准输入读取")
    inputs = run.add_mutually_exclusive_group()
    inputs.add_argument("--base", type=Path, help="导入初始 CSV")
    inputs.add_argument("--resume", type=Path, help="从快照继续，日志从下一笔开始")
    run.add_argument("--explain", nargs=3, metavar=("KEY","LEFT","RIGHT"),
                     help="逐笔追踪指定连接行的旧值、新值和三项差分")
    run.add_argument("--strategy", choices=("auto","terms"), default="auto",
                     help="auto 对逐键代价择优，terms 始终展开三项")
    run.add_argument("--work", action="store_true", help="比较增量与当前全量的配对乘法次数")
    run.add_argument("--through", type=int, help="停在此序号（含）")
    run.add_argument("--checkpoint", type=Path, help="成功后原子写入快照")
    run.add_argument("--verify", action="store_true", help="逐笔比对全量重算")
    run.add_argument("--json", action="store_true", help="将已提交的差分输出为 JSONL")
    read = cmds.add_parser("inspect", help="校验快照摘要并列出完整状态")
    read.add_argument("checkpoint", type=Path)
    read.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        if args.cmd == "replay":
            replay(args)
        else:
            seq, view = load(args.checkpoint)
            inspect(view, seq, args.json)
    except (ValueError, OSError, csv.Error, ArithmeticError) as exc:
        p.exit(2, f"差分合唱：{exc}\n")


if __name__ == "__main__":
    main()
