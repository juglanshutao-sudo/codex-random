#!/usr/bin/env python3
"""探空逆温簿 · 在 IGRA 2.2 相邻原始记录内识别严格升温段。"""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
from datetime import date
import gzip
import io
import json
import math
from pathlib import Path
from interlayers import merge_runs
import re
import shutil
import sys
import tempfile
import zipfile

MISSING = {-8888: "removed_by_igra", -9999: "missing_at_source"}
FLAGS = {" ", "A", "B"}
DEMO = Path(__file__).with_name("data") / "fairbanks-20000101.txt"
LAYER_FIELDS = ["first_line", "last_line", "base_m", "top_m", "depth_m", "base_c",
                "top_c", "rise_c", "max_step_m", "surface", "end_reason", "end_line"]


class FormatError(ValueError):
    pass


@contextmanager
def records(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = [m for m in archive.namelist() if m.lower().endswith(".txt")]
            if len(members) != 1:
                raise FormatError("ZIP 需要恰好一个 .txt 测站文件")
            with archive.open(members[0]) as member, io.TextIOWrapper(member, encoding="ascii") as stream:
                yield stream
    else:
        opener = gzip.open if path.suffix.lower() == ".gz" else open
        with opener(path, "rt", encoding="ascii") as stream:
            yield stream


def integer(text, name, number):
    if not re.fullmatch(r" *-?[0-9]+", text):
        raise FormatError(f"第 {number} 行 {name} 固宽整数损坏 {text!r}")
    return int(text)


def header(raw, number):
    if not raw.startswith("#") or len(raw) < 71:
        raise FormatError(f"第 {number} 行应为 71 列 IGRA 测次头，请检查前一头的 NUMLEV")
    station = raw[1:12]
    if not re.fullmatch("[A-Z0-9]{11}", station):
        raise FormatError(f"第 {number} 行站号无效 {station!r}")
    year = integer(raw[13:17], "YEAR", number)
    month = integer(raw[18:20], "MONTH", number)
    day = integer(raw[21:23], "DAY", number)
    hour = integer(raw[24:26], "HOUR", number)
    try:
        when = date(year, month, day).isoformat()
    except ValueError as exc:
        raise FormatError(f"第 {number} 行日期无效") from exc
    if hour not in [*range(24), 99]:
        raise FormatError(f"第 {number} 行 HOUR 应为 0–23 或 99")
    count = integer(raw[32:36], "NUMLEV", number)
    if count < 0:
        raise FormatError(f"第 {number} 行 NUMLEV 不能为负数")
    return dict(station=station, date=when, hour=hour, header_line=number,
                numlev=count, pressure_source=raw[37:45].strip(),
                nonpressure_source=raw[46:54].strip(), raw_header=raw)


def level(raw, number):
    if len(raw) < 51 or raw[0] not in "123" or raw[1] not in "012":
        raise FormatError(f"第 {number} 行层类型或长度无效，期望 51 列 IGRA 层记录")
    p = integer(raw[9:15], "PRESS", number)
    z = integer(raw[16:21], "GPH", number)
    t = integer(raw[22:27], "TEMP", number)
    issues = []
    for name, value, flag in (("GPH", z, raw[21]), ("TEMP", t, raw[27])):
        if value in MISSING:
            issues.append(f"{name}.{MISSING[value]}")
        if flag not in FLAGS:
            issues.append(f"{name}.unknown_flag[{flag}]")
    if raw[0] == "3" and t not in MISSING:
        issues.append("nonpressure_unexpected_temperature")
    return dict(line=number, raw=raw, type=raw[:2], surface=raw[1] == "1",
                block="nonpressure" if raw[0] == "3" else "pressure",
                pressure_pa=None if p == -9999 else p, pflag=raw[15], zflag=raw[21], tflag=raw[27],
                z_m=None if z in MISSING else z, t10=None if t in MISSING else t,
                issues=issues, warnings=[] if raw[15] in FLAGS else [f"PRESS.unknown_flag[{raw[15]}]"])


def profiles(stream, args):
    numbered = enumerate(stream, 1)
    for number, line in numbered:
        info = header(line.rstrip("\r\n"), number)
        selected = ((args.station is None or info["station"] == args.station)
                    and (args.date is None or info["date"] == args.date)
                    and (args.hour is None or info["hour"] == args.hour))
        points = []
        for offset in range(info["numlev"]):
            n, raw = next(numbered, (number + offset + 1, ""))
            if not raw or raw.startswith("#"):
                raise FormatError(f"第 {number} 行 NUMLEV={info['numlev']}，只读到 {offset} 层，第 {n} 行提前遇到新头或文件尾")
            if selected:
                points.append(level(raw.rstrip("\r\n"), n))
        if selected:
            yield info, points


def analyze(info, points, args):
    runs, gaps = [], []
    previous = base = None
    max_step = 0

    def finish(reason, line):
        nonlocal base, max_step
        if base is not None:
            rise = (previous["t10"] - base["t10"]) / 10
            depth = previous["z_m"] - base["z_m"]
            runs.append(dict(first_line=base["line"], last_line=previous["line"],
                                   base_m=base["z_m"], top_m=previous["z_m"], depth_m=depth,
                                   base_c=base["t10"]/10, top_c=previous["t10"]/10,
                                   rise_c=rise, max_step_m=max_step, surface=base["surface"],
                                   end_reason=reason, end_line=line))
        base, max_step = None, 0

    for current in points:
        n = current["line"]
        if current["issues"]:
            finish("invalid_level", n)
            gaps.append(dict(line=n, previous_line=previous["line"] if previous else None,
                             reasons=current["issues"]))
            previous = None
            continue
        if previous is not None:
            step = current["z_m"] - previous["z_m"]
            discontinuity = None
            if current["block"] != previous["block"]:
                discontinuity = "record_block_change"
            elif step <= 0:
                discontinuity = "height_not_increasing"
            elif step > args.max_gap:
                discontinuity = "height_gap"
            if discontinuity:
                finish(discontinuity, n)
                gaps.append(dict(line=n, previous_line=previous["line"], delta_z_m=step,
                                 reasons=[discontinuity]))
            elif current["t10"] > previous["t10"]:
                if base is None:
                    base = previous
                max_step = max(max_step, step)
            else:
                finish("isothermal" if current["t10"] == previous["t10"] else "cooling", n)
        previous = current
    finish("end_of_profile", None)
    def accepted(layer):
        return layer["rise_c"] >= args.min_rise and layer["depth_m"] >= args.min_depth

    layers = [run for run in runs if accepted(run)]
    comparison = {}
    if args.merge_thin:
        groups, decisions = merge_runs(runs, points, gaps, args.interlayer_depth, args.interlayer_drop)
        comparison["interlayer_review"] = dict(strict_count=len(layers), decisions=decisions,
                                               depth_exclusive_m=args.interlayer_depth,
                                               drop_inclusive_c=args.interlayer_drop)
        layers = [group for group in groups if accepted(group)]
    return dict(**info, **comparison, observations=points, layers=layers, gaps=gaps,
                usable_levels=sum(not p["issues"] for p in points),
                parameters=dict(min_rise_c=args.min_rise, min_depth_m=args.min_depth, max_gap_m=args.max_gap))


def display(report, output):
    h = report["hour"]
    clock = "时次未知" if h == 99 else f"{h:02d} UTC"
    print(f"{report['station']}  {report['date']}  {clock}  ·  头行 {report['header_line']}", file=output)
    print(f"有效高度温度 {report['usable_levels']}/{report['numlev']}  ·  逆温 {len(report['layers'])} 层  ·  中断记录 {len(report['gaps'])} 条", file=output)
    if "interlayer_review" in report:
        audit = report["interlayer_review"]
        print(f"薄夹层复核  严格 {audit['strict_count']} 层 → 合并后 {len(report['layers'])} 层  "
              f"夹层 < {audit['depth_exclusive_m']:g} m，回落 ≤ {audit['drop_inclusive_c']:g} °C", file=output)
    if report["layers"]:
        print("原始行       层底→层顶 (m)    厚度 (m)  升温 (°C)  地表标记  结束依据", file=output)
    for layer in report["layers"]:
        e = layer
        marker = "有" if e["surface"] else "无"
        end = e["end_reason"] + (f"@{e['end_line']}" if e["end_line"] else "")
        print(f"{e['first_line']:4d}–{e['last_line']:<4d} {e['base_m']:6d}→{e['top_m']:<6d} {e['depth_m']:8d} {e['rise_c']:10.1f}  {marker}         {end}", file=output)
        for bridge in e.get("interlayers", []):
            print(f"        纳入夹层 L{bridge['first_line']}–{bridge['last_line']}  "
                  f"{bridge['depth_m']} m，回落 {bridge['drop_c']:.1f} °C", file=output)
    counts = Counter(r for g in report["gaps"] for r in g["reasons"])
    if counts:
        print("中断原因 " + "  ".join(f"{k} ×{v}" for k,v in counts.items()), file=output)
    print(file=output)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path, nargs="?", default=DEMO, help="IGRA 站文件 .txt / .gz / 单成员 .zip；省略运行 Fairbanks 示例")
    p.add_argument("--station", help="完整 11 位测站编号")
    p.add_argument("--date", help="名义观测日期 YYYY-MM-DD")
    p.add_argument("--hour", type=int, choices=[*range(24), 99], metavar="UTC", help="名义观测小时，99 表示缺测")
    p.add_argument("--min-rise", type=float, default=0.5, help="最小整段升温 °C（含，默认 0.5）")
    p.add_argument("--min-depth", type=float, default=25, help="最小整段厚度 m（含，默认 25）")
    p.add_argument("--max-gap", type=float, default=500, help="最大相邻高度差 m（含，默认 500）")
    p.add_argument("--merge-thin", action="store_true", help="合并两个升温段之间有观测支持的薄夹层，并输出复核证据")
    p.add_argument("--interlayer-depth", type=float, help="夹层厚度须严格小于此值（m，合并模式默认 100）")
    p.add_argument("--interlayer-drop", type=float, help="夹层允许回落上限（°C，含，合并模式默认 0.5）")
    p.add_argument("--format", choices=["table","json","csv"], default="table", help="stdout 输出格式")
    p.add_argument("--plot", type=Path, help="为所选的单个测次输出独立 SVG 剖面")
    p.add_argument("--plot-top", type=float, help="绘图高度上限 m（海平面以上位势高度）")
    return p


def main():
    parser = arguments()
    args = parser.parse_args()
    if args.date:
        try:
            args.date = date.fromisoformat(args.date).isoformat()
        except ValueError:
            parser.error("日期应为有效的 YYYY-MM-DD")
    if not args.merge_thin and (args.interlayer_depth is not None or args.interlayer_drop is not None):
        parser.error("夹层界限需要 --merge-thin")
    if args.interlayer_depth is None:
        args.interlayer_depth = 100
    if args.interlayer_drop is None:
        args.interlayer_drop = 0.5
    for val in (args.min_rise, args.min_depth, args.max_gap, args.interlayer_depth, args.interlayer_drop):
        if not math.isfinite(val) or val < 0:
            parser.error("阈值须为非负有限数值")
    if args.max_gap == 0:
        parser.error("--max-gap 必须大于零")
    if args.plot_top is not None and (not args.plot or not math.isfinite(args.plot_top)):
        parser.error("--plot-top 需要 --plot 与有限高度")
    if args.plot and (args.plot.resolve() == args.file.resolve() or args.plot.suffix.lower() != ".svg"):
        parser.error("--plot 需要独立的 .svg 文件名")
    try:
        if args.plot and args.plot.exists() and args.plot.samefile(args.file):
            parser.error("--plot 与输入指向同一个文件")
        with records(args.file) as stream, tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="") as buffer:
            fields = ["station","date","hour","header_line",*LAYER_FIELDS]
            if args.merge_thin:
                fields.extend(["components", "interlayers"])
            writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
            if args.format == "json":
                buffer.write("[\n")
            elif args.format == "csv":
                writer.writeheader()
            count = 0
            for info, points in profiles(stream, args):
                count += 1
                if args.plot and count > 1:
                    raise FormatError("绘图需要单个测次；用 --station、--date、--hour 缩小选择")
                report = analyze(info, points, args)
                if args.format == "table":
                    display(report, buffer)
                elif args.format == "json":
                    if count > 1:
                        buffer.write(",\n")
                    json.dump(report, buffer, ensure_ascii=False, separators=(",", ":"))
                else:
                    for item in report["layers"]:
                        row = {**info, **item}
                        if args.merge_thin:
                            for key in ("components", "interlayers"):
                                row[key] = json.dumps(item[key], separators=(",", ":"))
                        writer.writerow(row)
            if not count:
                raise FormatError("没有符合选择的探空测次")
            if args.format == "json":
                buffer.write("\n]\n")
            if args.plot:
                from plot_profile import write_svg
                with tempfile.NamedTemporaryFile(dir=args.plot.parent, prefix=".sounding-", delete=False) as handle:
                    staged = Path(handle.name)
                try:
                    write_svg(staged, report, args.plot_top)
                    staged.replace(args.plot)
                finally:
                    staged.unlink(missing_ok=True)
            buffer.seek(0)
            shutil.copyfileobj(buffer, sys.stdout)
    except (OSError, ValueError, zipfile.BadZipFile, EOFError) as exc:
        parser.exit(2, f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    main()
