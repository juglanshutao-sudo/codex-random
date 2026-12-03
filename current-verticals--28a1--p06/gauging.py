"""河宽测流簿。Python 3.9+，仅使用标准库。"""
import argparse
import csv
import ctypes
import errno
from decimal import Decimal as D, getcontext
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

getcontext().prec = 160
FIELDS = "vertical_id station_m depth_m method v06_m_s v02_m_s v08_m_s".split()
EXTRA = "line start_m end_m width_m area_m2 mean_m_s discharge_m3_s".split()
BANKS = {"left_bank", "right_bank"}
UNSUPPORTED = {"pier": "桥墩", "ice": "冰下", "wall": "非零深垂直岸", "island": "岛屿"}
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


def number(row, field):
    value = row[field]
    if len(value) > 24 or not DECIMAL.fullmatch(value):
        raise ValueError(f"{field} 需要 24 个字符以内的有限十进制数")
    return D(value)


def csv_records(reader):
    while True:
        first = reader.line_num + 1
        try:
            cells = next(reader)
        except StopIteration:
            return
        except csv.Error as exc:
            end = max(first, reader.line_num)
            raise ValueError(f"第 {first} 至 {end} 行：CSV 格式错误，请检查引号、分隔符及字段长度") from exc
        if first != reader.line_num:
            raise ValueError(f"第 {first} 至 {reader.line_num} 行：每条垂线应独占一行")
        yield first, cells


def parse(data):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    entries = csv_records(reader)
    if next(entries, (0, None))[1] != FIELDS:
        raise ValueError("首行应为 " + ",".join(FIELDS) + "（米及米/秒）")
    records, ids = [], set()
    for line, cells in entries:
        try:
            if len(cells) != len(FIELDS) or any("\n" in v or "\r" in v for v in cells):
                raise ValueError("每行必须有七列，空速度格仍保留逗号")
            row = dict(zip(FIELDS, (v.strip() for v in cells)))
            label, method = row['vertical_id'], row['method']
            if not label or label in ids:
                raise ValueError("垂线号为空或重复")
            ids.add(label)
            x, d = number(row, 'station_m'), number(row, 'depth_m')
            if x < 0 or (records and x <= records[-1][1]):
                raise ValueError("距起点应非负，沿测绳严格递增，请核对原表顺序")
            if method in UNSUPPORTED:
                raise ValueError(UNSUPPORTED[method] + "超出自然水边配置")
            if method in BANKS:
                if d != 0:
                    raise ValueError("非零深岸端超出自然水边配置")
                required = set()
            elif method in {"0.6", "0.2+0.8"}:
                if d <= 0:
                    raise ValueError("内点水深应大于零，干点或岛屿超出配置")
                required = {"v06_m_s"} if method == "0.6" else {"v02_m_s","v08_m_s"}
            else:
                raise ValueError("未知测速方法或岸端类型")
            if {f for f in FIELDS[4:] if row[f]} != required:
                raise ValueError(f"{method} 速度字段不匹配，请核对点位和空格")
            speed = None
            if required:
                speed = sum(number(row, f) for f in required) / len(required)
            records.append((row, x, d, speed, line))
        except ValueError as error:
            raise ValueError(f"第 {line} 行：{error}") from error
    if len(records) < 3:
        raise ValueError("至少需要两岸和一条内点垂线")
    if {records[0][0]['method'], records[-1][0]['method']} != BANKS:
        raise ValueError("首末行各须标明一侧自然水边 left_bank / right_bank")
    for row, _, _, _, line in records[1:-1]:
        if row['method'] in BANKS:
            raise ValueError(f"第 {line} 行：中间岸端或多汊超出配置")
    return records


def plain(n):
    if n == 0:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def compute(data):
    records = parse(data)
    panels, active = [], []
    total_area = forward = reverse = D(0)
    for i, (row, x, d, speed, line) in enumerate(records):
        start = x if i == 0 else (records[i-1][1] + x) / 2
        end = x if i+1 == len(records) else (x + records[i+1][1]) / 2
        width = end - start
        area = width * d
        q = area * (speed or D(0))
        total_area += area
        forward += max(q, 0)
        reverse += min(q, 0)
        panels.append(dict(row, line=line, start_m=plain(start), end_m=plain(end),
                           width_m=plain(width), area_m2=plain(area),
                           mean_m_s="" if speed is None else plain(speed),
                           discharge_m3_s=plain(q)))
        if speed is not None:
            active.append((q, row["vertical_id"], line))
    peak = max(abs(q) for q, _, _ in active)
    gross = forward - reverse
    # 绝对部分流量份额在正负流抵消时仍有定义；全零时无最大项。
    share_pct = plain((peak * 100 / gross).quantize(D("0.0001"))) if gross else None
    leaders = [{"gross_share_pct": share_pct, "vertical_id": label, "line": line, "discharge_m3_s": plain(q)}
               for q, label, line in active if abs(q) == peak and peak != 0]
    return panels, {"profile": "open-water-natural-banks", "input_sha256": hashlib.sha256(data).hexdigest(),
                    "start_bank": records[0][0]["method"], "verticals_measured": len(active),
                    "channel_width_m": plain(records[-1][1]-records[0][1]),
                    "area_m2": plain(total_area), "gross_panel_discharge_m3_s": plain(gross),
                    "forward_m3_s": plain(forward),
                    "reverse_m3_s": plain(reverse), "net_discharge_m3_s": plain(forward + reverse),
                    "largest_absolute_panels": leaders}


def rename_new(stage, dest):
    # POSIX 普通 rename 可以覆盖现有空目录。内核的排他重命名一次完成发布。
    if sys.platform == "win32":
        os.rename(stage, dest)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        # AT_FDCWD, RENAME_NOREPLACE
        result = libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(dest), 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        # RENAME_EXCL
        result = libc.renamex_np(os.fsencode(stage), os.fsencode(dest), 4)
    else:
        raise ValueError("此系统缺少安全发布所需的排他目录重命名")
    if result != 0:
        code = ctypes.get_errno()
        if code in (errno.EEXIST, errno.ENOTEMPTY):
            raise ValueError(f"输出目录已存在，请指定新目录：{dest}")
        raise OSError(code, os.strerror(code), dest)


def publish(dest, rows, summary):
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"输出目录已存在，请指定新目录：{dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=dest.parent))
    try:
        with (stage / "verticals.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, FIELDS + EXTRA, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        (stage / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
        rename_new(stage, dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description="从 SI 制现场测流簿复核断面流量")
    parser.add_argument("input", type=Path, help="UTF-8 垂线 CSV")
    parser.add_argument("output", type=Path, help="新建结果目录，内含逐行 CSV 和 JSON 摘要")
    parser.add_argument("--profile", required=True, help="现场断面条件：natural、ice、pier 或 wall")
    args = parser.parse_args()
    try:
        if args.profile != "natural":
            raise ValueError("超出配置，仅支持明渠、无障碍、两端零深的自然水边")
        rows, summary = compute(args.input.read_bytes())
        publish(args.output, rows, summary)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"测流簿错误：{error}\n")
    print(f"净流量 {summary['net_discharge_m3_s']} m³/s  断面面积 {summary['area_m2']} m²")
    leads = "、".join(f"{p['vertical_id']}（第 {p['line']} 行，{p['discharge_m3_s']} m³/s，占绝对部分流量和 {p['gross_share_pct']}%）"
                     for p in summary["largest_absolute_panels"])
    print("按绝对部分流量回查：" + (leads or "全部内点流量为零"))


if __name__ == "__main__":
    main()
