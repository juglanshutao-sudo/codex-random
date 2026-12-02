"""Audit display copy and reopen a portable pixel proof."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from bitmap_font import read_font
from proof_archive import load, pbm, proof_bytes, seal
from proof_diff import compare


def bounds(points):
    if not points:
        return None
    xs, ys = zip(*points)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def screen_size(value):
    try:
        w, h = map(int, value.lower().split("x"))
        if 0 < w and 0 < h and w * h <= 4_194_304:
            return w, h
    except ValueError:
        pass
    raise ValueError("屏幕尺寸使用 WxH 正整数，最多 4194304 像素")


def audit(font, copy, width, height, x_start, baseline, step):
    stride = (width + 7) // 8
    pixels = [bytearray(stride) for _ in range(height)]
    missing = Counter()
    lines = []
    chars = covered = 0
    unique = set()
    text = copy.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    rows = text.split("\n") if text else []
    if text.endswith("\n"):
        rows.pop()
    for number, line in enumerate(rows, 1):
        pen = x_start
        ink = set()
        entries = []
        for column, ch in enumerate(line, 1):
            chars += 1
            unique.add(ch)
            code = f"U+{ord(ch):04X}"
            glyph = font.glyphs.get(ord(ch))
            info = {"column": column, "char": ch, "code": code, "pen_x": pen}
            if glyph is None:
                missing[code] += 1
                info["status"] = "missing"
            else:
                covered += 1
                translated = {(pen + x, baseline + y) for x, y in glyph.points}
                visible = {(x, y) for x, y in translated if 0 <= x < width and 0 <= y < height}
                for x, y in visible:
                    pixels[y][x // 8] |= 128 >> (x % 8)
                info.update(status="mapped", glyph=glyph.name, bdf_line=glyph.line,
                            advance=glyph.advance, ink=bounds(translated),
                            clipped=len(translated) - len(visible))
                ink.update(translated)
                pen += glyph.advance
            entries.append(info)
        clipped = sum(not (0 <= x < width and 0 <= y < height) for x, y in ink)
        lines.append(dict(line=number, text=line, baseline=baseline, advance=pen - x_start,
                          ink=bounds(ink), clipped=clipped, entries=entries))
        baseline += step
    return {"format": "glyph-ration/1", "screen": [width, height], "font": font.name,
            "missing_policy": "skip; zero advance", "chars": chars, "covered": covered,
            "unique_chars": len(unique), "unique_covered": len(unique) - len(missing),
            "missing": dict(missing), "lines": lines, "rows_hex": [r.hex() for r in pixels]}


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = file.name
        try:
            file.write(data)
            file.close()
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)


def summary(report):
    print(f"字形覆盖 {report['covered']}/{report['chars']} 次，"
          f"{report['unique_covered']}/{report['unique_chars']} 个不同字符")
    for line in report["lines"]:
        missing = [f"{e['column']}={e['code']}" for e in line["entries"] if e["status"] == "missing"]
        print(f"L{line['line']}  行进 {line['advance']} px  墨迹 {line['ink']}  "
              f"裁掉 {line['clipped']} px  缺字 {', '.join(missing) or '无'}")


def open_proof(path):
    report, bits = load(path)
    if report["format"] == "glyph-ration/1":
        print(f"{path.name}：旧版存档无像素摘要，已复核逐字汇总。", file=sys.stderr)
    return report, bits


def main():
    parser = argparse.ArgumentParser(description="字模点验 · 单色嵌入式显示 UTF-8 校样")
    sub = parser.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="用 BDF 检查 UTF-8 文案")
    check.add_argument("font", type=Path)
    check.add_argument("copy", type=Path)
    check.add_argument("--size", default="128x64")
    check.add_argument("--x", type=int, default=0)
    check.add_argument("--baseline", type=int)
    check.add_argument("--step", type=int, help="相邻基线间距")
    check.add_argument("--out", type=Path, required=True, help="输出 JSON 校样")
    check.add_argument("--strict", action="store_true", help="缺字或裁切返回 3，仍然保存")
    show = sub.add_parser("show", help="重读保存的校样，可导出 1:1 PBM")
    show.add_argument("report", type=Path)
    show.add_argument("--pbm", type=Path)
    diff = sub.add_parser("diff", help="比较同屏旧稿与新稿")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--pbm", type=Path, help="仅显示点亮或熄灭的位置")
    diff.add_argument("--strict", action="store_true", help="缺字次数或同行裁切增加时返回 3")
    args = parser.parse_args()
    try:
        if args.cmd == "check":
            w, h = screen_size(args.size)
            f, c = args.font.read_bytes(), args.copy.read_bytes()
            font = read_font(f)
            base = font.ascent if args.baseline is None else args.baseline
            step = font.ascent + font.descent if args.step is None else args.step
            if step <= 0:
                raise ValueError("基线间距应大于零")
            if args.out.resolve() in (args.font.resolve(), args.copy.resolve()):
                raise ValueError("输出路径与输入重合")
            report = audit(font, c, w, h, args.x, base, step)
            report["sources"] = {"bdf": [args.font.name, digest(f)], "utf8": [args.copy.name, digest(c)]}
            seal(report)
            atomic_write(args.out, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
            summary(report)
            return 3 if args.strict and (report["missing"] or any(l["clipped"] for l in report["lines"])) else 0
        if args.cmd == "diff":
            old, old_bits = open_proof(args.before)
            new, new_bits = open_proof(args.after)
            if args.pbm and args.pbm.resolve() in (args.before.resolve(), args.after.resolve()):
                raise ValueError("PBM 路径与存档重合")
            changed, regression = compare(old, new, old_bits, new_bits)
            if args.pbm:
                atomic_write(args.pbm, pbm(*old["screen"], changed))
            return 3 if args.strict and regression else 0
        report, bits = open_proof(args.report)
        if args.pbm and args.pbm.resolve() == args.report.resolve():
            raise ValueError("PBM 路径与存档重合")
        summary(report)
        if args.pbm:
            atomic_write(args.pbm, pbm(*report["screen"], bits))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"字模点验：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
