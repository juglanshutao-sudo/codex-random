#!/usr/bin/env python3
"""第十格记分簿 — 十瓶制单局原始分离线核对。"""
import argparse
import csv
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

from tenpin import LedgerError, add, next_rack, notation, replacement, rows


def apply(frames, event):
    if not isinstance(event, dict) or not isinstance(event.get("balls"), list):
        raise LedgerError("无效的投球事件")
    balls = event["balls"]
    if not balls or any(type(p) is not int or not 0 <= p <= 10 for p in balls):
        raise LedgerError("事件倒瓶须为 0 至 10 的整数")
    words = list(map(str, balls))
    if set(event) == {"op", "balls"} and event["op"] == "roll":
        return add(frames, words)
    if (set(event) == {"op", "frame", "balls"} and event["op"] == "fix"
            and type(event["frame"]) is int):
        return replacement(frames, event["frame"], words)
    raise LedgerError("无法识别的事件种类或字段")


def load(path, at=None):
    record = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(record, dict) or set(record) != {"format", "events"}
            or record["format"] != "tenpin-ledger/1" or not isinstance(record["events"], list)):
        raise LedgerError("无法识别的记分文件格式")
    count = len(record["events"])
    if at is not None and not 0 <= at <= count:
        raise LedgerError(f"事件序号须在 0 至 {count} 之间")
    frames = []
    snapshot = []
    for i, event in enumerate(record["events"], 1):
        try:
            frames = apply(frames, event)
        except LedgerError as exc:
            raise LedgerError(f"存档事件 {i} 无效：{exc}") from exc
        if i == at:
            snapshot = frames
    return record, frames if at is None else snapshot


def save(path, record):
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False,
                                         encoding="utf-8") as out:
            tmp_path = out.name
            json.dump(record, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp_path, path)
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


def show(frames, tsv=False):
    table = list(rows(frames))
    if tsv:
        out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
        out.writerow(("格", "记号", "格分", "累计", "状态", "红利来源(格.球=瓶数)"))
        out.writerows(table)
        return
    print(" 格   投球     格分   累计   状态 / 红利来源")
    for n, marks, points, total, state, bonus in table:
        p = "·" if points is None else str(points)
        t = "·" if total is None else str(total)
        print(f" {n:>2}   {marks:<4}     {p:>2}    {t:>3}   {state}  {bonus}".rstrip())
    n = len(frames)
    balls = frames[-1] if frames else []
    rack = next_rack(n, balls)
    if n == 10 and rack is None:
        print(f"完赛 · {table[-1][3]} 分")
    else:
        if rack is None or not frames:
            n, balls = n + 1, []
            rack = next_rack(n, balls)
        label = "新架" if rack.fresh else "同架"
        print(f"下一球 · 第 {n} 格第 {len(balls) + 1} 球 · {label} · 余 {rack.standing} 瓶")


def final_score(card):
    if len(card) == 10 and next_rack(10, card[-1]) is None:
        return list(rows(card))[-1][3]
    return None


def display_change(value):
    if value is None:
        return "待定"
    return "无" if value == "" else value


def preview(frames, updated, revision):
    print(f"预演 · 基于事件 {revision} · 未写入")
    labels = ("投球", "格分", "累计", "状态", "红利来源")
    for before, after in zip(rows(frames), rows(updated)):
        if before == after:
            continue
        print(f"第 {before[0]} 格")
        for label, old, new in zip(labels, before[1:], after[1:]):
            if old != new:
                print(f"  {label}  {display_change(old)} → {display_change(new)}")
    old, new = final_score(frames), final_score(updated)
    old_label = "未完赛" if old is None else f"{old} 分"
    new_label = "未完赛" if new is None else f"{new} 分"
    change = "" if old is None or new is None else f"（{new - old:+d}）"
    print(f"终局  {old_label} → {new_label}{change}")


def process(args):
    path = args.file
    if args.action in ("show", "export", "history", "preview"):
        at = getattr(args, "at", None)
        record, frames = load(path, at)
        if args.action == "show" and at is not None:
            print(f"回看 · 事件 {at} / {len(record['events'])}")
        if args.action == "preview":
            preview(frames, replacement(frames, args.frame, args.balls), len(record["events"]))
        elif args.action == "history":
            for i, event in enumerate(record["events"], 1):
                print(i, json.dumps(event, ensure_ascii=False))
        else:
            show(frames, tsv=args.action == "export")
        return
    # Lock the directory inode, which remains stable across atomic file replacement.
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        if args.action == "new":
            if os.path.lexists(path):
                raise LedgerError("该路径已存在，请选择新的存档名称")
            record, frames = {"format": "tenpin-ledger/1", "events": []}, []
        else:
            record, frames = load(path)
            if args.action == "roll":
                updated = add(frames, args.balls)
                prior = sum(map(len, frames))
                pins = [p for frame in updated for p in frame][prior:]
                event = {"op": "roll", "balls": pins}
            else:
                count = len(record["events"])
                if args.if_event is not None and args.if_event != count:
                    raise LedgerError(f"预期事件 {args.if_event}，实际为 {count}，请重新预演")
                updated = replacement(frames, args.frame, args.balls)
                event = {"op": "fix", "frame": args.frame, "balls": updated[args.frame - 1]}
                print(f"更正第 {args.frame} 格 · {notation(args.frame, frames[args.frame - 1])}"
                      f" → {notation(args.frame, updated[args.frame - 1])}")
            record["events"].append(event)
            frames = updated
        save(path, record)
        os.fsync(directory)
    finally:
        os.close(directory)
    show(frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd, help_text in (("new", "建立空白记分簿"), ("roll", "追加一球或多球"),
                           ("preview", "预演更正并比较各格变化"),
                           ("fix", "用正确的全部投球替换指定格"), ("show", "重开记分簿"),
                           ("export", "向标准输出导出 TSV"), ("history", "列出原始变更事件")):
        p = sub.add_parser(cmd, help=help_text)
        p.add_argument("file", type=Path, help="JSON 记分文件")
        if cmd in ("show", "export"):
            p.add_argument("--at", type=int, help="回看执行第 N 个事件后的记分卡；0 为空局")
        if cmd == "fix":
            p.add_argument("--if-event", type=int, help="仅当最新事件仍为 N 才提交更正")
        if cmd in ("fix", "preview"):
            p.add_argument("frame", type=int, help="格号 1–10")
        if cmd in ("roll", "fix", "preview"):
            p.add_argument("balls", nargs="+", help="数字、X、/、-，或紧凑记号如 8/")
    try:
        process(parser.parse_args())
    except (LedgerError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"记分簿：{exc}\n")


if __name__ == "__main__":
    main()
