#!/usr/bin/env python3
"""瓦片验界 • MBTiles sparse coverage and lossless XYZ extraction."""
import argparse
from contextlib import closing
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

from geometry import bounds, windows

EXTENSIONS = {"png": "png", "jpg": "jpg", "jpeg": "jpg", "webp": "webp",
              "pbf": "pbf", "image/png": "png", "image/jpeg": "jpg",
              "image/webp": "webp", "image/avif": "avif"}


def line(file, record):
    file.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def metadata(db):
    result = {}
    for key, value in db.execute("SELECT name,value FROM metadata"):
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("metadata must contain text keys and values")
        if key in result:
            raise ValueError(f"duplicate metadata key {key!r}")
        result[key] = value
    if result.get("scheme", "tms").lower() != "tms":
        raise ValueError("only the MBTiles TMS row scheme is supported")
    return result


def suffix(declared, data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"\x1f\x8b"):
        return "pbf" if declared == "pbf" else "gz"
    if data[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    return declared or "bin"


def scan(db, z, areas, tile_file, missing_file, tile_dir, extension, check_formats=False):
    n = 1 << z
    present = 0
    rect_count = 0
    total_bytes = 0
    conflicts = unverified = 0
    payload = ", tile_data" if tile_dir is not None else (", substr(tile_data,1,16)" if check_formats else "")
    sql = f"""SELECT tile_column,tile_row,typeof(tile_data),length(tile_data){payload}
              FROM tiles WHERE zoom_level=? AND tile_column BETWEEN ? AND ?
              AND tile_row BETWEEN ? AND ? ORDER BY tile_column,tile_row"""
    for area in areas:
        def record_gap(a, b):
            count = 0
            for rect in area.gap(a, b):
                line(missing_file, {"z": z, **asdict(rect), "tiles": rect.size,
                                    "bounds": bounds(z, rect.x0, rect.x1, rect.y0, rect.y1)})
                count += 1
            return count

        cursor = 0
        for x, row, kind, size, *data in db.execute(sql, (z, area.x0, area.x1,
                                                          n - 1 - area.y1, n - 1 - area.y0)):
            if type(x) is not int or type(row) is not int:
                raise ValueError(f"non-integer tile address at z={z}")
            y = n - 1 - row
            if kind != "blob" or not size:
                raise ValueError(f"empty or non-BLOB payload at {z}/{x}/{y}")
            index = area.offset(x, y)
            if cursor > index:
                raise ValueError(f"duplicate tile at {z}/{x}/{y}")
            rect_count += record_gap(cursor, index)
            cursor = index + 1
            entry = {"z": z, "x": x, "y": y, "tms_row": row, "bytes": size,
                     "bounds": bounds(z, x, x, y, y)}
            if data:
                detected = suffix(None, data[0])
                raster = {"png", "jpg", "avif", "webp"}
                mismatch = (extension in raster and detected not in (extension, "bin")) or (
                    extension == "pbf" and detected in raster)
                if mismatch:
                    entry["format_conflict"] = {"declared": extension, "signature": detected}
                    conflicts += 1
                if detected == "bin" or detected == "gz":
                    unverified += 1
            if tile_dir is not None:
                relative = Path(str(z), str(x), f"{y}.{suffix(extension, data[0])}")
                target = tile_dir / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data[0])
                entry.update(path=f"tiles/{relative.as_posix()}",
                             sha256=hashlib.sha256(data[0]).hexdigest())
            line(tile_file, entry)
            present += 1
            total_bytes += size
        rect_count += record_gap(cursor, area.size)
    expected = sum(area.size for area in areas)
    report = {"z": z, "windows": [asdict(w) for w in areas], "expected": expected,
            "present": present, "missing": expected - present, "missing_rectangles": rect_count,
            "payload_bytes": total_bytes}
    if check_formats or conflicts or unverified:
        report.update(format_conflicts=conflicts, unverified_signatures=unverified)
    return report


def process(source, out, zooms, bbox, extract, check_formats=False):
    plans = [(z, windows(z, bbox)) for z in sorted(set(zooms))]
    uri = source.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        meta = metadata(db)
        ext = EXTENSIONS.get(meta.get("format", "").lower())
        out.mkdir(parents=False)
        try:
            tile_dir = out / "tiles" if extract else None
            if tile_dir is not None:
                tile_dir.mkdir()
            with (out / "present.jsonl").open("w", encoding="utf-8") as present, \
                 (out / "missing.jsonl").open("w", encoding="utf-8") as missing:
                levels = [scan(db, z, areas, present, missing, tile_dir, ext, check_formats)
                          for z, areas in plans]
            report = {"schema": "tilepier/1", "mode": "extract" if extract else "audit",
                      "source_file": source.name, "metadata": meta,
                      "bbox_wsen": bbox, "levels": levels}
            report["complete"] = all(level["missing"] == 0 for level in levels)
            # Publish the completion marker only after streams have closed.
            tmp = out / ".summary.tmp"
            tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            tmp.rename(out / "summary.json")
        except BaseException:
            shutil.rmtree(out)
            raise
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="mode")
    for mode, help_text in [("audit", "核对范围，写现有瓦片与缺瓦清单"),
                            ("extract", "核对范围并导出 XYZ 原始瓦片及 SHA-256")]:
        command = sub.add_parser(mode, help=help_text)
        command.add_argument("source", type=Path, help="输入 MBTiles")
        command.add_argument("output", type=Path, help="新的输出目录（父目录须存在）")
        command.add_argument("-z", "--zoom", required=True, action="append", type=int,
                             help="请求层级 0–30，可重复")
        command.add_argument("--bbox", nargs=4, type=float, metavar=("W", "S", "E", "N"),
                             default=[-180, -90, 180, 90], help="经纬度，西经界大于东经界表示跨日界线")
        command.add_argument("--require-complete", action="store_true",
                             help="有缺瓦时写完报告后以 3 退出")
        command.add_argument("--check-formats", action="store_true",
                             help="核对已知载荷头与声明；确认冲突写入清单并以 4 退出")
    args = parser.parse_args(argv)
    try:
        report = process(args.source, args.output, args.zoom, args.bbox, args.mode == "extract", args.check_formats)
    except (OSError, sqlite3.Error, ValueError) as err:
        print(f"tilepier: {err}", file=sys.stderr)
        return 2
    for level in report["levels"]:
        print("z={z}  present={present}/{expected}  missing={missing}  bytes={payload_bytes}"
              .format(**level))
    print(args.output / "summary.json")
    if args.check_formats and any(row["format_conflicts"] for row in report["levels"]):
        return 4
    return 3 if args.require_complete and not report["complete"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
