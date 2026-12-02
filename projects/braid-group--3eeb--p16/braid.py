"""Compare two words in the classical braid group; inspect and replay evidence."""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import finite
from action import BudgetExceeded, action
from replay import SCHEMA, read_certificate, verify


def parse_word(raw, n):
    tokens = raw.split()
    if any(re.fullmatch(r"[+-]?[0-9]+", token) is None for token in tokens):
        raise ValueError("交叉词应为空格分隔的有符号整数，空串表示单位元")
    word = [int(token) for token in tokens]
    if any(not 1 <= abs(i) < n for i in word):
        raise ValueError(f"每个交叉下标的绝对值须在 1 到 {n - 1} 之间")
    return word


def free_word(word):
    if not word:
        return "1"
    return " ".join(f"x{abs(i)}" + ("^-1" if i < 0 else "") for i in word)


def save_certificate(path, record):
    # Replace only after the entire record has been flushed and closed.
    path = Path(path)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
        tmp = out.name
        try:
            json.dump(record, out, ensure_ascii=False)
            out.write("\n")
            out.close()
            os.replace(tmp, path)
        finally:
            Path(tmp).unlink(missing_ok=True)


def compare(args):
    if not 2 <= args.strands <= 256:
        raise ValueError("股数范围为 2 至 256")
    left = parse_word(args.left, args.strands)
    right = parse_word(args.right, args.strands)
    if args.max_letters < args.strands:
        raise ValueError("字母上限须覆盖初始基元")
    if args.compact and args.images:
        raise ValueError("--compact 寻找置换见证；查看全部自由群映像请单独使用 --images")
    record = finite.find_witness(args.strands, left, right) if args.compact else None
    a = b = None
    if record is None:
        images = []
        for side, word in (("左词", left), ("右词", right)):
            try:
                images.append(action(args.strands, word, max_letters=args.max_letters))
            except BudgetExceeded as exc:
                raise BudgetExceeded(f"{side} — {exc}") from exc
        a, b = images
        first = next((i for i in range(args.strands) if a[i] != b[i]), None)
        if first is not None:
            record = dict(schema=SCHEMA, strands=args.strands, left=left, right=right,
                          generator=first + 1, left_image=list(a[first]), right_image=list(b[first]))
    result = {"equivalent": record is None, "strands": args.strands}
    if record:
        result["witness"] = record
        if args.certificate:
            save_certificate(args.certificate, record)
    if args.images:
        result["left_images"], result["right_images"] = a, b
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print("等价" if record is None else "不等价")
        if record:
            g = record["generator"]
            if record["schema"] == finite.SCHEMA:
                print(f"x{g} 在 S₇ 中的置换（列号 0 至 6）")
                print("左映像 ", *record["left_values"][g-1])
                print("右映像 ", *record["right_values"][g-1])
            else:
                print(f"x{g} 左映像  {free_word(record['left_image'])}\nx{g} 右映像  {free_word(record['right_image'])}")
        if args.images:
            for i, (u, v) in enumerate(zip(a, b), 1):
                print(f"x{i}  左  {free_word(u)}  |  右  {free_word(v)}")
        if args.certificate:
            print(f"已保存不等证书 {args.certificate}" if record else "本次等价，无不等证书")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="辫词档案 · 用 Artin 自同构判定辫词相等")
    commands = parser.add_subparsers(dest="command", required=True)
    cmp = commands.add_parser("compare", help="比较两份辫词")
    cmp.add_argument("--strands", type=int, required=True, help="固定股数（2–256）")
    cmp.add_argument("--left", required=True, help="左词，如 --left='1 -2'")
    cmp.add_argument("--right", required=True, help="右词，如 --right=''")
    cmp.add_argument("--images", action="store_true", help="显示全部自由生成元的两份约化映像")
    cmp.add_argument("--compact", action="store_true", help="先寻找有限置换不等证书；碰撞时退回完整映像")
    cmp.add_argument("--json", action="store_true", help="输出结构化结果")
    cmp.add_argument("--certificate", type=Path, help="若不等，保存 JSON 不等证书")
    check = commands.add_parser("verify", help="重放自由群或有限置换证书并核对原始命题")
    check.add_argument("certificate", type=Path)
    check.add_argument("--expect-strands", type=int, help="核对预期命题的股数，与两份预期词一起使用")
    check.add_argument("--expect-left", help="核对预期左词")
    check.add_argument("--expect-right", help="核对预期右词")
    for cmd in (cmp, check):
        cmd.add_argument("--max-letters", type=int, default=100_000, help="自由群计算的中间约化字母上限，默认 100000；置换重放只用固定大小的表")
    args = parser.parse_args(argv)
    try:
        if args.command == "compare":
            return compare(args)
        record = read_certificate(args.certificate)
        if args.max_letters < 1:
            raise ValueError("验证上限须为正整数")
        expected = (args.expect_strands, args.expect_left, args.expect_right)
        if any(value is not None for value in expected):
            if any(value is None for value in expected):
                raise ValueError("核对命题须同时给出 --expect-strands、--expect-left、--expect-right")
            n, left, right = expected
            if not 2 <= n <= 256:
                raise ValueError("预期股数范围为 2 至 256")
            statement = (n, parse_word(left, n), parse_word(right, n))
            if not isinstance(record, dict) or statement != tuple(record.get(k) for k in ("strands", "left", "right")):
                raise ValueError("证书原始命题与预期命题不同")
        if isinstance(record, dict) and record.get("schema") == finite.SCHEMA:
            finite.verify(record)
        else:
            verify(record, args.max_letters)
        print(f"不等证书验证通过 · x{record['generator']} · {record['strands']} 股")
        for label, side in (("左词", "left"), ("右词", "right")):
            print(label, " ".join(map(str, record[side])) or "∅")
        return 0
    except BudgetExceeded as exc:
        print(f"未决（资源上限）  {exc}", file=sys.stderr)
        return 3
    except (ValueError, OSError, RecursionError) as exc:
        print(f"输入或文件错误  {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
