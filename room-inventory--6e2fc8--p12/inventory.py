#!/usr/bin/env python3
"""排印可逆双联稿。用 --help 查看命令与参数。"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from collation import collate
from loom import ManuscriptError, compare, load, reading, shift
from press import plates, print_pdf


def pretty(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def publish_file(path, data):
    # Hard link publishes a fully written regular file only if the name is free.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_text(data, encoding="utf-8")
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def export(book, stride, destination, pdf):
    if destination.exists():
        raise ManuscriptError(f"输出目录已存在：{destination}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        working = Path(tmp)
        folder = working / "edition"
        folder.mkdir()
        right = shift(book, stride)
        for name, doc in [("left", book), ("right", right)]:
            (folder / f"{name}.json").write_text(pretty(doc), encoding="utf-8")
            (folder / f"{name}.txt").write_text(reading(doc), encoding="utf-8")
        proof = compare(load(folder / "left.json"), load(folder / "right.json"), stride)
        if not (proof["forward_equal"] and proof["inverse_equal"]):
            raise ManuscriptError("排版前的往返校验失败")
        (folder / "collation.txt").write_text(collate(book, right, stride), encoding="utf-8")
        (folder / "proof.json").write_text(pretty(proof), encoding="utf-8")
        files = []
        for n, svg in enumerate(plates(book, right), 1):
            path = folder / f"sheet-{n:02d}.svg"
            path.write_text(svg, encoding="utf-8")
            files.append(path)
        if pdf:
            print_pdf(files, folder, working)
        folder.rename(destination)
    print(f"{destination}  ·  {len(files)} 张双联  ·  还原校验通过")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for action, help_text in [("read", "输出可朗读的净稿"), ("shift", "另存带标记位移稿"),
                              ("verify", "核验另一份独立稿件"), ("export", "导出双联印版和校样")]:
        p = subs.add_parser(action, help=help_text)
        p.add_argument("source", type=Path, help="UTF-8 JSON 稿件")
        if action in {"shift", "export"}:
            p.add_argument("destination", type=Path, help="尚未使用的输出路径")
        if action == "verify":
            p.add_argument("companion", type=Path)
        p.add_argument("--by", type=int, default=0 if action == "read" else 1, help="有符号位移")
        if action == "export":
            p.add_argument("--pdf", action="store_true", help="同时生成独立 PDF")
    p = subs.add_parser("collate", help="将两份已保存稿件的逐行差异另存为独立校样")
    p.add_argument("source", type=Path)
    p.add_argument("companion", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--by", type=int, help="预期位移，默认取两稿 phase 之差")
    args = parser.parse_args(argv)
    try:
        book = load(args.source)
        if args.action == "read":
            print(reading(shift(book, args.by)), end="")
        elif args.action == "shift":
            publish_file(args.destination, pretty(shift(book, args.by)))
        elif args.action == "collate":
            right = load(args.companion)
            stride = right["phase"] - book["phase"] if args.by is None else args.by
            publish_file(args.destination, collate(book, right, stride))
        elif args.action == "verify":
            report = compare(book, load(args.companion), args.by)
            print(pretty(report), end="")
            return 0 if report["forward_equal"] and report["inverse_equal"] else 1
        else:
            export(book, args.by, args.destination, args.pdf)
        return 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"稿件错误：{error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
