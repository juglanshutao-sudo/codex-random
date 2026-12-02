"""Validation shared by proof readers and comparison tools."""
from collections import Counter
import hashlib
import json
import re


def expect(condition, message):
    if not condition:
        raise ValueError("校样存档：" + message)


def is_int(value):
    return type(value) is int


def checksum(report):
    body = {k: v for k, v in report.items() if k != "proof_sha256"}
    canonical = json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True,
                           allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def seal(report):
    report["format"] = "glyph-ration/2"
    report["proof_sha256"] = checksum(report)


def rectangle(box):
    return box is None or (isinstance(box, list) and len(box) == 4 and all(map(is_int, box))
                           and box[0] < box[2] and box[1] < box[3])


def validate_lines(report):
    missing = Counter()
    mapped = set()
    chars = covered = 0
    lines = report["lines"]
    expect(isinstance(lines, list), "行明细需要数组")
    for number, line in enumerate(lines, 1):
        label = f"第 {number} 行"
        text, entries = line["text"], line["entries"]
        expect(isinstance(text, str) and isinstance(entries, list) and len(text) == len(entries),
               label + "文字与字符明细不同长")
        expect(is_int(line["line"]) and line["line"] == number and is_int(line["baseline"]),
               label + "行号或基线无效")
        chars += len(entries)
        advance = 0
        pen = entries[0]["pen_x"] if entries else 0
        boxes = []
        clips = []
        for col, (ch, entry) in enumerate(zip(text, entries), 1):
            code = f"U+{ord(ch):04X}"
            expect(is_int(entry["column"]) and entry["column"] == col and entry["char"] == ch
                   and entry["code"] == code and is_int(entry["pen_x"]) and entry["pen_x"] == pen,
                   label + f"第 {col} 列与文字或光标不符")
            if entry["status"] == "missing":
                missing[code] += 1
                continue
            expect(entry["status"] == "mapped", label + "字符状态无效")
            mapped.add(code)
            covered += 1
            dx, box, clipped = entry["advance"], entry["ink"], entry["clipped"]
            expect(is_int(dx) and rectangle(box) and is_int(clipped) and clipped >= 0
                   and isinstance(entry["glyph"], str) and is_int(entry["bdf_line"])
                   and entry["bdf_line"] > 0, label + "字形度量无效")
            if box is not None:
                boxes.append(box)
                expect(clipped <= (box[2]-box[0])*(box[3]-box[1]), label + "裁切超过包围盒")
            else:
                expect(clipped == 0, label + "空字形裁切无效")
            clips.append(clipped)
            pen += dx
            advance += dx
        union = None
        if boxes:
            union = [min(b[0] for b in boxes), min(b[1] for b in boxes),
                     max(b[2] for b in boxes), max(b[3] for b in boxes)]
        expect(is_int(line["advance"]) and line["advance"] == advance and
               rectangle(line["ink"]) and line["ink"] == union, label + "行进或墨迹合计不符")
        expect(is_int(line["clipped"]) and max(clips, default=0) <= line["clipped"] <= sum(clips),
               label + "裁切合计无效")
    expect(mapped.isdisjoint(missing), "相同编码的覆盖状态不一致")
    for key, expected in (("chars", chars), ("covered", covered), ("unique_chars", len(mapped)+len(missing)),
                          ("unique_covered", len(mapped))):
        expect(is_int(report[key]) and report[key] == expected, key + " 与明细汇总不符")
    expect(isinstance(report["missing"], dict) and all(map(is_int, report["missing"].values()))
           and report["missing"] == dict(missing), "缺字计数与明细汇总不符")


def raster(report):
    version = report["format"]
    expect(version in ("glyph-ration/1", "glyph-ration/2"), "无法识别格式版本")
    expect(isinstance(report["screen"], list) and len(report["screen"]) == 2
           and all(map(is_int, report["screen"])), "屏幕尺寸无效")
    w, h = report["screen"]
    expect(w > 0 and h > 0 and w*h <= 4_194_304, "屏幕尺寸无效")
    rows = report["rows_hex"]
    expect(isinstance(rows, list) and len(rows) == h, "位图行数不符")
    bits = bytearray()
    stride = (w+7)//8
    padding = (1 << (-w % 8)) - 1
    for row in rows:
        expect(isinstance(row, str) and len(row) == 2*stride
               and re.fullmatch(r"[0-9a-fA-F]+", row), "位图行的十六进制编码或长度错误")
        decoded = bytes.fromhex(row)
        expect(not decoded[-1] & padding, "位图行尾的填充位非零")
        bits.extend(decoded)
    validate_lines(report)
    if version == "glyph-ration/2":
        expect(isinstance(report.get("proof_sha256"), str) and report["proof_sha256"] == checksum(report),
               "SHA-256 校验失败，像素或报告数据有变化")
    else:
        expect("proof_sha256" not in report, "版本与摘要字段不符")
    return bytes(bits)


def pbm(width, height, bits):
    return f"P4\n{width} {height}\n".encode() + bits


def proof_bytes(report):
    bits = raster(report)
    return pbm(*report["screen"], bits)


def parse_pairs(pairs):
    obj = {}
    for key, value in pairs:
        expect(key not in obj, "JSON 字段重复")
        obj[key] = value
    return obj


def load(path):
    report = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=parse_pairs)
    expect(isinstance(report, dict), "顶层应为对象")
    return report, raster(report)
