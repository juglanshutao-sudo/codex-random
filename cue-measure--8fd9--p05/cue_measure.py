#!/usr/bin/env python3
"""Reflow WebVTT captions, keeping cue timing lines untouched."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from layout import arrange, measure
from wcwidth import __version__ as width_version

STAMP = r"(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
TIMING = re.compile(rf"({STAMP})[ \t]+-->[ \t]+({STAMP})(?:[ \t]+.*)?")
HEADER = re.compile(r"WEBVTT(?:[ \t].*)?")

def milliseconds(stamp):
    value = 0
    clock, ms = stamp.split(".")
    for part in clock.split(":"):
        value = 60 * value + int(part)
    return value * 1000 + int(ms)


def export(data, width, lines, cps):
    source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    if "\x00" in source:
        raise ValueError("文件内含 NUL")
    blocks = re.split(r"(\n(?:[ \t]*\n)+)", source)
    first = blocks[0].split("\n", 1)[0]
    if not HEADER.fullmatch(first) or "-->" in blocks[0]:
        raise ValueError("缺少 WEBVTT 文件头或头部空行")
    records = []
    for i in range(2, len(blocks), 2):
        body = blocks[i].rstrip("\n")
        if not body:
            continue
        parts = body.split("\n")
        if re.match(r"NOTE(?:$|[ \t])", parts[0]) or parts[0] in ("STYLE", "REGION"):
            continue
        idx = 0 if "-->" in parts[0] else 1
        timing = TIMING.fullmatch(parts[idx]) if idx < len(parts) else None
        ordinal = len(records) + 1
        if not timing:
            raise ValueError(f"第 {ordinal} 条无法解析时间行")
        start, end = map(milliseconds, timing.groups())
        if end <= start:
            raise ValueError(f"第 {ordinal} 条结束时间必须晚于开始")
        payload = "\n".join(parts[idx+1:])
        output, before, count, reason = arrange(payload, width, lines)
        after = before if output == payload else measure(output)[0]
        speed = None if count is None else count * 1000 / (end-start)
        flags = [reason] if reason else []
        if speed is not None and speed > cps:
            flags.append("high-speed")
        records.append(dict(number=ordinal, id=parts[0] if idx else None, timing=parts[idx],
                            before_widths=before, after_widths=after, visible_graphemes=count,
                            cps=None if speed is None else round(speed, 3),
                            changed=output != payload, diagnostics=flags))
        if output != payload:
            blocks[i] = "\n".join(parts[:idx+1] + [output]) + blocks[i][len(body):]
    rendered = "".join(blocks).encode("utf-8")
    report = dict(schema_version=1, input_sha256=hashlib.sha256(data).hexdigest(),
                  output_sha256=hashlib.sha256(rendered).hexdigest(), wcwidth=width_version,
                  limits=dict(cells=width, lines=lines, cps=cps), cues=records,
                  summary=dict(cues=len(records), changed=sum(c['changed'] for c in records),
                               flagged=sum(bool(c['diagnostics']) for c in records)))
    return rendered, report


def publish(destination, rendered, report):
    if os.path.lexists(destination):
        raise ValueError(f"输出目录已存在，请使用新的目录: {destination}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        (stage / "captions.vtt").write_bytes(rendered)
        (stage / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)
                                           + "\n", encoding="utf-8")
        stage.rename(destination)


def main():
    parser = argparse.ArgumentParser(description="为 WebVTT 重新断行，输出字幕和逐条诊断。")
    parser.add_argument("source", type=Path, help="UTF-8 WebVTT 输入文件")
    parser.add_argument("out", type=Path, help="新建的输出目录")
    parser.add_argument("--width", type=int, default=38, help="每行最多显示格（默认 38）")
    parser.add_argument("--lines", type=int, default=2, help="每条最多行数（默认 2）")
    parser.add_argument("--cps", type=float, default=17, help="每秒可见非空白字素阈值（默认 17）")
    args = parser.parse_args()
    try:
        if min(args.width, args.lines, args.cps) <= 0 or not math.isfinite(args.cps):
            raise ValueError("宽度、行数和速率必须为正有限数")
        rendered, report = export(args.source.read_bytes(), args.width, args.lines, args.cps)
        publish(args.out, rendered, report)
    except (OSError, ValueError) as err:
        parser.exit(2, f"cue-measure: {err}\n")
    print(json.dumps(report["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
