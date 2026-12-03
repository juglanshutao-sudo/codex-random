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
from urllib.parse import urlsplit

from trajectory import Survey

COLS = ["md", "inc_deg", "azi_deg"]
FRAME_FIELDS = {"name","length_unit","north_reference","md_datum","vertical_datum",
                "tie_north","tie_east","tie_tvd"}
BASIS_FIELDS = ("length_unit","north_reference","horizontal_datum","md_datum","vertical_datum")
CONTROL_COLS = ["control_id","md","north","east","tvd"]
FORMAT = "dogleg-meridian/2"
LEGACY_FORMAT = "dogleg-meridian/1"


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


def checked_provenance(prov):
    fields = {"source_url","source_record","attribution","rights","rights_url","fields"}
    if not isinstance(prov, dict) or prov.keys() != fields:
        raise ValueError("provenance 必须包含 " + ", ".join(sorted(fields)))
    for name in ("source_record","attribution","rights"):
        if not isinstance(prov[name], str) or not prov[name].strip():
            raise ValueError(f"provenance 缺少 {name}")
    for name in ("source_url","rights_url"):
        url = prov[name]
        if url is None:  # An internal source or unpublished licence may have no public URL.
            continue
        if not isinstance(url, str) or urlsplit(url).scheme not in ("http","https") or not urlsplit(url).netloc:
            raise ValueError(f"provenance 的 {name} 需要 HTTP(S) URL 或 null")
    origins = prov["fields"]
    if not isinstance(origins, dict) or origins.keys() != set(COLS):
        raise ValueError("provenance.fields 需要三个输入字段的来源")
    if not all(isinstance(v, str) and v.strip() for v in origins.values()):
        raise ValueError("provenance.fields 的字段来源不能为空")


def checked_frame(frame):
    if not isinstance(frame, dict) or frame.keys() - {"provenance","horizontal_datum"} != FRAME_FIELDS:
        raise ValueError("坐标约定字段必须包括 " + ", ".join(sorted(FRAME_FIELDS)))
    if "horizontal_datum" in frame:
        if not isinstance(frame["horizontal_datum"], str) or not frame["horizontal_datum"].strip():
            raise ValueError("horizontal_datum 需声明水平坐标原点和坐标系")
    if "provenance" in frame:
        checked_provenance(frame["provenance"])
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
        if not isinstance(doc, dict) or doc.get("format") not in (FORMAT, LEGACY_FORMAT):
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


def audit_controls(survey, controls_path, basis_path, limit):
    if limit < 0:
        raise ValueError("--limit 必须大于或等于零")
    basis = strict_json(basis_path.read_text(encoding="utf-8-sig"))
    if not isinstance(basis, dict) or basis.keys() != set(BASIS_FIELDS):
        raise ValueError("控制点坐标约定需要 " + ", ".join(BASIS_FIELDS))
    for key in BASIS_FIELDS:
        if not isinstance(basis[key], str) or not basis[key].strip():
            raise ValueError(f"控制点坐标约定缺少 {key}")
        if key not in survey.frame:
            raise ValueError(f"轨迹缺少 {key}；请核实原表并在 frame 中补充约定")
        if survey.frame[key] != basis[key]:
            raise ValueError(f"无法比较 {key}：轨迹 {survey.frame[key]!r}，控制点 {basis[key]!r}")
    rows = []
    seen = set()
    with controls_path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, strict=True)
        if next(reader, None) != CONTROL_COLS:
            raise ValueError("控制点表头应为 " + ",".join(CONTROL_COLS))
        for fields in reader:
            if not fields:
                continue
            line = f"控制点行 {reader.line_num}"
            if len(fields) != len(CONTROL_COLS):
                raise ValueError(f"{line} 需要五列")
            ident = fields[0].strip()
            if not ident or ident in seen:
                raise ValueError(f"{line} 的 control_id 为空或重复：{ident!r}")
            seen.add(ident)
            md, *coords = [finite(v,f"{line} 的 {col}") for col,v in zip(CONTROL_COLS[1:],fields[1:])]
            try:
                model = survey.at(md)
            except ValueError as e:
                raise ValueError(f"{line} {ident}：{e}") from None
            row = dict(control_id=ident, md=md)
            row.update({k:model[k] for k in ("kind","from_station","to_station","from_md","to_md","fraction")})
            for axis, value in zip(("north","east","tvd"), coords):
                row[f"control_{axis}"] = value
                row[f"model_{axis}"] = model[axis]
                row[f"delta_{axis}"] = value - model[axis]
            distance = math.hypot(row["delta_north"],row["delta_east"],row["delta_tvd"])
            if not math.isfinite(distance):
                raise ValueError(f"{line} {ident} 距离超过数值范围")
            row.update(distance=distance, limit=limit, status="exceeds" if distance>limit else "pass",
                       survey=survey.frame["name"], **basis)
            rows.append(row)
    if not rows:
        raise ValueError("至少需要一个外部控制点")
    return rows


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
                       ("save","保存带来源摘要和坐标约定的自含 JSON"),
                       ("audit","按测深比较外部控制点三坐标，逐项报告超限")):
        arg = modes.add_parser(name, description=desc, help=desc)
        arg.add_argument("input", type=Path, help="三列 CSV 或保存的轨迹 JSON")
        if name == "query":
            arg.add_argument("md", nargs="+", help="以原测深单位表示的查询值")
        if name == "audit":
            arg.add_argument("--controls", type=Path, required=True, help="控制点 CSV")
            arg.add_argument("--control-frame", type=Path, required=True, help="控制点坐标约定 JSON")
            arg.add_argument("--limit", required=True, help="三维距离上限，单位与坐标相同")
        arg.add_argument("--frame", type=Path, help="CSV 必需的坐标约定 JSON")
        arg.add_argument("-o","--output", type=Path, required=name=="save",
                         help="输出文件，默认打印 CSV 到标准输出")
    check = modes.add_parser("verify-source", help="核对外部 CSV 的原始字节与档案中保存的 SHA-256")
    check.add_argument("input", type=Path, help="本程序保存的 JSON 档案")
    check.add_argument("csv", type=Path, help="待核对的原始 CSV")
    args = parser.parse_args()
    if args.mode == "verify-source":
        _, data = read_survey(args.input, None)
        actual = hashlib.sha256(args.csv.read_bytes()).hexdigest()
        if actual != data.get("source_sha256"):
            raise ValueError(f"来源 CSV 的 SHA-256 不符：档案 {data.get('source_sha256')}，实际 {actual}")
        print(f"SHA-256 一致  {actual}  {args.csv.name}")
        return
    survey, data = read_survey(args.input, args.frame)
    if args.mode == "audit":
        limit = finite(args.limit, "--limit")
        rows = audit_controls(survey, args.controls, args.control_frame, limit)
        write(args.output, export_csv(rows), (args.input, args.frame, args.controls, args.control_frame))
        excess = sum(r["status"] == "exceeds" for r in rows)
        print(f"检查 {len(rows)} 个控制点，超限 {excess} 个", file=sys.stderr)
        return 3 if excess else 0
    if args.mode == "save":
        content = json.dumps(dict(format=FORMAT, sha256=digest(data), survey=data),
                             ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    else:
        depths = survey.depths if args.mode == "stations" else [finite(x,"MD") for x in args.md]
        content = export_csv([survey.at(md) for md in depths])
    write(args.output, content, (args.input, args.frame))


if __name__ == "__main__":
    try:
        sys.exit(command())
    except (ValueError, OSError, csv.Error, RecursionError) as e:
        print(f"错误：{e}", file=sys.stderr)
        sys.exit(2)
