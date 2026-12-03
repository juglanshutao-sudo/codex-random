#!/usr/bin/env python3
"""行集交换命令行。"""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from rowset import LIMIT, RowSet, decode


def rows(path):
    with open(path, encoding="utf-8") as source:
        for line, text in enumerate(source, 1):
            token = text.strip()
            if not token:
                continue
            if not token.isascii() or not token.isdecimal() or int(token) >= LIMIT:
                raise ValueError(f"{path}:{line}: expected one unsigned 32-bit decimal integer")
            yield int(token)


def publish(path, data):
    target = Path(path)
    with NamedTemporaryFile(dir=target.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_bytes(data)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="读写 32 位 portable Roaring 行号集合")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd, help_text in [
        ("encode", "将逐行十进制整数编码成 portable 文件"),
        ("decode", "在标准输出逐行列出全部成员"),
        ("info", "按类型汇总容器，列出每桶的基数和载荷字节数"),
        ("rank", "统计不大于指定行号的成员"),
        ("select", "读取指定序号的行号，序号从零开始"),
        ("count", "统计半开区间 [start,end) 内的行号"),
        ("and", "求交集"), ("or", "求并集"), ("diff", "求左集减右集"),
    ]:
        p = sub.add_parser(cmd, help=help_text, description=help_text)
        p.add_argument("input")
        if cmd in ("and", "or", "diff"):
            p.add_argument("right")
        if cmd in ("encode", "and", "or", "diff"):
            p.add_argument("output")
        if cmd in ("rank", "select"):
            p.add_argument("number", type=int)
        if cmd == "count":
            p.add_argument("start", type=int)
            p.add_argument("end", type=int)
    args = parser.parse_args(argv)
    if args.cmd == "encode":
        publish(args.output, RowSet.from_rows(rows(args.input)).encode())
        return
    data = Path(args.input).read_bytes()
    rowset = decode(data)
    if args.cmd == "decode":
        for row in rowset:
            print(row)
    elif args.cmd == "info":
        sizes = {kind: 0 for kind in ("array", "bitmap", "run")}
        entries = []
        for key in rowset.keys:
            c = rowset.entries[key]
            sizes[c.kind] += 1
            entries.append(dict(high16=key, kind=c.kind, cardinality=c.size,
                                payload_bytes=len(c.wire())))
        print(json.dumps(dict(bytes=len(data), cardinality=rowset.size, containers=sizes,
                              buckets=entries), indent=2))
    elif args.cmd in ("and", "or", "diff"):
        other = decode(Path(args.right).read_bytes())
        publish(args.output, rowset.operation(other, args.cmd).encode())
    elif args.cmd == "count":
        print(rowset.count(args.start, args.end))
    else:
        print(getattr(rowset, args.cmd)(args.number))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
    except (OSError, ValueError) as error:
        sys.exit(f"rows: {error}")
