#!/usr/bin/env python3
"""Offline survey reconstruction, inspection and portable archive I/O."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from trajectory import Survey

COLS = ["md", "inc_deg", "azi_deg"]
FRAME_FIELDS = {"name","length_unit","north_reference","md_datum","vertical_datum",
                "tie_north","tie_east","tie_tvd"}
FORMAT = "dogleg-meridian/1"


def finite(value, label):
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} 需要有限数值")
    try:
        result = float(value)
    except (ValueError, OverflowError):
        raise ValueError(f"{label} 需要有限数值") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} 需要有限数值")
    return result


def checked_frame(frame):
    if not isinstance(frame, dict) or frame.keys() != FRAME_FIELDS:
        raise ValueError("坐标约定字段必须包括 " + ", ".join(sorted(FRAME_FIELDS)))
    for field in ("name","north_reference","length_unit","md_datum","vertical_datum"):
        if not isinstance(frame[field], str) or not frame[field].strip():
            raise ValueError(f"坐标约定缺少 {field}")
    if frame["length_unit"] not in ("m","ft"):
        raise ValueError("length_unit 需要 m 或 ft")
    if frame["north_reference"] not in ("grid","true","magnetic","local"):
        raise ValueError("north_reference 需要 grid、true、magnetic 或 local")
    return {**frame, **{k:finite(frame[k], k) for k in ("tie_north","tie_east","tie_tvd")}}


def checked_row(row, location):
    if not isinstance(row, (list, tuple)) or len(row) != 3:
        raise ValueError(f"{location} 需要 md,inc_deg,azi_deg 三列")
    return [finite(v, f"{location} 的 {k}") for k,v in zip(COLS,row)]


def strict_json(text):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"JSON 重复字段 {key}")
            obj[key] = value
        return obj
    return json.loads(text, object_pairs_hook=pairs)


def digest(data):
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False,
                         allow_nan=False, separators=(",",":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def read_survey(path, frame_path):
    raw = path.read_bytes()
    content = raw.decode("utf-8-sig")
    if content.lstrip().startswith("{") or path.suffix.lower() == ".json":
        if frame_path:
            raise ValueError("档案已包含坐标约定，请省略 --frame")
        doc = strict_json(content)
        if not isinstance(doc, dict) or doc.get("format") != FORMAT:
            raise ValueError("不支持的轨迹档案格式")
        data = doc.get("survey")
        if not isinstance(data, dict) or doc.get("sha256") != digest(data):
            raise ValueError("档案摘要校验失败")
        if not isinstance(data.get("stations"), list) or "frame" not in data:
            raise ValueError("档案缺少测站或坐标约定")
        rows = [checked_row(row, f"档案测站 {i}") for i,row in enumerate(data["stations"],1)]
        frame = checked_frame(data["frame"])
    else:
        if not frame_path:
            raise ValueError("CSV 输入必须用 --frame 明确坐标约定")
        frame = checked_frame(strict_json(frame_path.read_text(encoding="utf-8-sig")))
        reader = csv.reader(io.StringIO(content, newline=""), strict=True)
        if next(reader, None) != COLS:
            raise ValueError("CSV 表头应为 md,inc_deg,azi_deg")
        rows = [checked_row(row, f"CSV 行 {reader.line_num}") for row in reader if row]
        data = dict(frame=frame, stations=rows, source_file=path.name,
                    source_sha256=hashlib.sha256(raw).hexdigest())
    return Survey(rows, frame), data


def export_csv(rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def write(path, content, inputs):
    if not path:
        sys.stdout.write(content)
        return
    for source in inputs:
        if source and (source.resolve() == path.resolve() or
                       (path.exists() and source.samefile(path))):
            raise ValueError("输出指向输入文件，请使用另一个路径")
    pending = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="",
                                         dir=path.parent, delete=False) as f:
            pending = Path(f.name)
            f.write(content)
        os.replace(pending, path)
    finally:
        if pending and pending.exists():
            pending.unlink()


def command():
    parser = argparse.ArgumentParser(description="从测站重建井轨，按测深查 N/E/TVD 和区段弯曲强度")
    modes = parser.add_subparsers(dest="mode", required=True)
    for name, desc in (("stations","导出原始测站坐标"),("query","查询给定 MD，保持输入顺序"),
                       ("save","保存带来源摘要和坐标约定的自含 JSON")):
        arg = modes.add_parser(name, description=desc, help=desc)
        arg.add_argument("input", type=Path, help="三列 CSV 或保存的轨迹 JSON")
        if name == "query":
            arg.add_argument("md", nargs="+", help="以原测深单位表示的查询值")
        arg.add_argument("--frame", type=Path, help="CSV 必需的坐标约定 JSON")
        arg.add_argument("-o","--output", type=Path, required=name=="save",
                         help="输出文件，默认打印 CSV 到标准输出")
    args = parser.parse_args()
    survey, data = read_survey(args.input, args.frame)
    if args.mode == "save":
        content = json.dumps(dict(format=FORMAT, sha256=digest(data), survey=data),
                             ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    else:
        depths = survey.depths if args.mode == "stations" else [finite(x,"MD") for x in args.md]
        content = export_csv([survey.at(md) for md in depths])
    write(args.output, content, (args.input, args.frame))


if __name__ == "__main__":
    try:
        command()
    except (ValueError, OSError, csv.Error, RecursionError) as e:
        print(f"错误：{e}", file=sys.stderr)
        sys.exit(2)
