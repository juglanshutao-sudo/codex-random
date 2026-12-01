#!/usr/bin/env python3
"""Reconstruct audit-ready GNSS epochs from a single receiver's NMEA file."""
import argparse
from collections import Counter, deque
from contextlib import nullcontext
from datetime import date, datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tempfile

DAY_US = 86_400_000_000
DECIMAL = re.compile(r"-?\d+(?:\.\d+)?\Z", re.ASCII)
ADVICE = {
    "non_ascii": "记录含非 ASCII 字节，检查串口设置与输入格式。",
    "bad_frame": "需要以 $ 开头的完整单行 NMEA 文本。",
    "too_long": "行长超过 4096 字节，按行号与摘要检查源文件。",
    "missing_checksum": "缺少星号与两位十六进制校验。",
    "bad_checksum_format": "校验后缀必须为两位十六进制。",
    "checksum_mismatch": "句体 XOR 校验不一致，该行不参与对钟。",
    "bad_header": "无法识别 talker 和语句标识。",
    "bad_time": "UTC 需为 hhmmss 加可选的 1–6 位小数。",
    "bad_date": "RMC 日期须为有效的 ddmmyy。",
    "bad_position": "度分范围、半球或坐标完整性有误。",
    "gga_no_fix": "GGA 质量 0 表示无定位。",
    "gga_non_gnss": "GGA 标示推算、人工、模拟或未知质量。",
    "rmc_void": "RMC 状态未确认定位有效。",
    "rmc_mode": "RMC 模式未确认卫星定位。",
    "bad_measurement": "GGA 测量值或单位无效，检查源字段。",
    "gga_only": "附近没有符合条件的同 talker RMC，无法确定日期。",
    "rmc_only": "只有 RMC 的日期和位置，缺少 GGA 质量互证。",
    "ambiguous": "日期、近邻并列或近邻竞争导致无法唯一配对。",
    "position_conflict": "两条报文的坐标分离超过阈值。",
}

def clock_us(value):
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})(?:\.(\d{1,6}))?", value, re.ASCII)
    if not m:
        return None
    h, minute, s = map(int, m.groups()[:3])
    if h > 23 or minute > 59 or s > 59:
        return None
    return ((h * 60 + minute) * 60 + s) * 1_000_000 + int((m[4] or "").ljust(6, "0"))

def calendar(value):
    if not re.fullmatch(r"\d{6}", value, re.ASCII):
        return None
    day, month, year = (int(value[i:i+2]) for i in (0,2,4))
    try:
        return date(1900 + year if year >= 80 else 2000 + year, month, day)
    except ValueError:
        return None

def position(value, side, axis):
    maximum, degrees, directions = (90, 2, "NS") if axis == "lat" else (180, 3, "EW")
    if side not in tuple(directions) or not re.fullmatch(rf"\d{{{degrees+2}}}(?:\.\d+)?", value, re.ASCII):
        raise ValueError
    whole, minutes = int(value[:degrees]), float(value[degrees:])
    if minutes >= 60 or whole > maximum or (whole == maximum and minutes != 0):
        raise ValueError
    return (whole + minutes / 60) * (-1 if side == directions[1] else 1)

def problem(row, code, **extra):
    return {"line":row["line"], "code":code, "message":ADVICE[code], "raw":row["raw"], **extra}

def measurement(value, unit="", expected=""):
    if not value:
        return None
    if not DECIMAL.fullmatch(value) or unit != expected or not math.isfinite(float(value)):
        raise ValueError
    return float(value)

def decode(stream):
    rows, issues, ignored_types = [], [], Counter()
    count = blank = 0
    digest = hashlib.sha256()
    for count, original in enumerate(stream, 1):
        digest.update(original)
        data = original.removesuffix(b"\n").removesuffix(b"\r")
        raw = data[:4096].decode("ascii", errors="backslashreplace")
        row = {"line": count, "raw": raw}
        if not data:
            blank += 1
            continue
        if len(data) > 4096:
            issues.append(problem(row, "too_long", bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
            continue
        if not data.isascii():
            issues.append(problem(row,"non_ascii",raw_hex=data.hex()))
            continue
        if not raw.startswith("$"):
            issues.append(problem(row,"bad_frame"))
            continue
        body, star, check = raw[1:].partition("*")
        if not star or not re.fullmatch(r"[a-fA-F0-9]{2}",check):
            issues.append(problem(row,"bad_checksum_format" if star else "missing_checksum"))
            continue
        computed = 0
        for c in body.encode("ascii"):
            computed ^= c
        if computed != int(check,16):
            issues.append(problem(row,"checksum_mismatch",expected=f"{computed:02X}",received=check))
            continue
        f = body.split(",")
        if not re.fullmatch(r"[A-Z][A-Z0-9]{4,}", f[0]):
            issues.append(problem(row,"bad_header"))
            continue
        kind = f[0][2:]
        if kind not in {"GGA","RMC"}:
            ignored_types[f[0]] += 1
            continue
        f.extend([""] * max(0, 15-len(f)))
        defects = []
        t = clock_us(f[1])
        row.update(talker=f[0][:2], kind=kind, clock=f[1], time_us=t, defects=defects)
        if t is None:
            defects.append("bad_time")
        lat_i = 2 if kind == "GGA" else 3
        try:
            row["coordinates"] = [position(f[lat_i+2],f[lat_i+3],"lon"),position(f[lat_i],f[lat_i+1],"lat")]
        except ValueError:
            row["coordinates"] = None
            defects.append("bad_position")
        if kind == "RMC":
            d = calendar(f[9])
            row.update(date=d.isoformat() if d else None, status=f[2], mode=f[12], nav_status=f[13])
            if not d:
                defects.append("bad_date")
            if f[2] != "A":
                defects.append("rmc_void")
            if f[12] not in {"", "A", "D", "F", "R", "P"}:
                defects.append("rmc_mode")
        else:
            quality = int(f[6]) if re.fullmatch(r"[0-9]",f[6]) else None
            row.update(quality=quality)
            if quality == 0:
                defects.append("gga_no_fix")
            elif quality not in {1,2,3,4,5}:
                defects.append("gga_non_gnss")
            try:
                row["satellites"] = int(f[7]) if re.fullmatch(r"[0-9]{1,2}",f[7]) else None
                if f[7] and row["satellites"] is None:
                    raise ValueError
                row["hdop"] = measurement(f[8])
                if row["hdop"] is not None and row["hdop"] < 0:
                    raise ValueError
                row["alt_msl_m"] = measurement(f[9], f[10], "M")
                row["geoid_m"] = measurement(f[11], f[12], "M")
            except ValueError:
                defects.append("bad_measurement")
        issues.extend(problem(row, code) for code in defects)
        rows.append(row)
    return rows, issues, {"lines":count, "blank":blank, "ignored":sum(ignored_types.values()),
                          "ignored_by_type":dict(ignored_types), "input_sha256":digest.hexdigest()}

def utc(day, micros):
    return datetime.fromisoformat(day) + timedelta(microseconds=micros)

def timestamp(dt):
    return dt.isoformat() + "Z"

def separation(a,b):
    lon1, lat1, lon2, lat2 = map(math.radians, [*a,*b])
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 12_742_017.6 * math.asin(math.sqrt(min(1.0,h)))

def candidates(rows, tolerance_us, line_window):
    edges = {r["line"]:[] for r in rows}
    recent = deque()
    for row in rows:
        while recent and row["line"]-recent[0]["line"] > line_window:
            recent.popleft()
        if row["time_us"] is None or (row["kind"] == "RMC" and not row["date"]):
            continue
        for other in recent:
            if other["talker"] != row["talker"] or other["kind"] == row["kind"]:
                continue
            g,r = (row,other) if row["kind"]=="GGA" else (other,row)
            delta = (g["time_us"] - r["time_us"] + DAY_US//2) % DAY_US - DAY_US//2
            if abs(delta) <= tolerance_us:
                g_day = utc(r["date"],r["time_us"] + delta).date().isoformat()
                edges[g["line"]].append((abs(delta), r["line"],g_day))
                edges[r["line"]].append((abs(delta), g["line"],g_day))
        recent.append(row)
    best = {}
    for row in rows:
        options = sorted(edges[row["line"]])
        if not options:
            continue
        if row["kind"] == "GGA" and len({x[2] for x in options}) > 1:
            continue
        if len(options) == 1 or options[0][0] < options[1][0]:
            best[row["line"]] = options[0][1]
    return edges, {i:j for i,j in best.items() if best.get(j)==i}

def reconcile(stream, tolerance_us, line_window, conflict_m):
    rows, issues, summary = decode(stream)
    index = {row["line"]:row for row in rows}
    edges, pairs = candidates(rows,tolerance_us,line_window)
    features = []
    for row in rows:
        n = row["line"]
        partner = pairs.get(n)
        if partner is not None and partner < n:
            continue
        sources = [row,index[partner]] if partner is not None else [row]
        by_kind = {x["kind"]:x for x in sources}
        g, r = by_kind.get("GGA"), by_kind.get("RMC")
        coords = stamp = signed_ms = distance = None
        if r and r["time_us"] is not None and r["date"]:
            epoch = utc(r["date"],r["time_us"])
            if g:
                delta = (g["time_us"] - r["time_us"] + DAY_US//2) % DAY_US - DAY_US//2
                signed_ms = delta/1000
                epoch += timedelta(microseconds=delta)
            stamp = timestamp(epoch)
        if g and r and g["coordinates"] and r["coordinates"]:
            distance = separation(g["coordinates"],r["coordinates"])
        invalid = any(x["defects"] for x in sources)
        conflicting = distance is not None and distance > conflict_m
        if conflicting:
            for item in sources:
                issues.append(problem(item,"position_conflict",source_lines=[x["line"] for x in sources],
                                      separation_m=round(distance,3)))
        if invalid:
            state = "invalid"
        elif conflicting:
            state = "conflict"
        elif partner is not None:
            state, coords = "paired", g["coordinates"]
        elif edges[n]:
            state = "ambiguous"
        else:
            state = "gga_only" if g else "rmc_only"
            if r:
                coords = r["coordinates"]
        if partner is None:
            reason = "ambiguous" if edges[n] else ("gga_only" if g else "rmc_only")
            issues.append(problem(row,reason,candidate_lines=sorted(x[1] for x in edges[n])))
        props = {"state":state,"utc":stamp,"gga_minus_rmc_ms":signed_ms,
                 "separation_m":round(distance,3) if distance is not None else None,
                 "sources":[{k:v for k,v in x.items() if k!="time_us"} for x in sources]}
        features.append({"type":"Feature","id":n,"properties":props,
                         "geometry":{"type":"Point","coordinates":coords} if coords else None})
    issues.sort(key=lambda i:i["line"])
    summary.update(features=len(features), mapped=sum(f["geometry"] is not None for f in features),
                   states=dict(Counter(f["properties"]["state"] for f in features)),issue_count=len(issues),
                   settings={"tolerance_ms":tolerance_us/1000,"line_window":line_window,"conflict_m":conflict_m})
    return {"type":"FeatureCollection","features":features}, issues, summary

def export(target, geo, issues, summary):
    """Reserve destination exclusively and install the complete bundle together."""
    target.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=target.parent,prefix=".fixbook-") as scratch:
            stage = Path(scratch)/"bundle"
            stage.mkdir()
            for name, value in [("fixes.geojson",geo),("summary.json",summary)]:
                with (stage/name).open("w",encoding="utf-8") as out:
                    json.dump(value,out,ensure_ascii=False,indent=2,allow_nan=False)
                    out.write("\n")
            with (stage/"issues.jsonl").open("w",encoding="utf-8") as out:
                for entry in issues:
                    out.write(json.dumps(entry,ensure_ascii=False,allow_nan=False)+"\n")
            stage.replace(target)
    except BaseException:
        if target.is_dir() and not any(target.iterdir()):
            target.rmdir()
        raise

def main():
    parser = argparse.ArgumentParser(description="航迹对钟簿 · 从 NMEA 日志重建可审计的定位观测")
    parser.add_argument("input",help="ASCII NMEA 日志，或 - 以读取标准输入")
    parser.add_argument("--out",required=True,type=Path,help="新建结果目录，父目录须已存在")
    parser.add_argument("--tolerance-ms",default=350,type=float,help="最大时差，毫秒，默认 350")
    parser.add_argument("--line-window",default=64,type=int,help="候选最大物理行距，默认 64")
    parser.add_argument("--conflict-m",default=25,type=float,help="坐标分歧阈值，米，默认 25")
    args = parser.parse_args()
    if not 0 <= args.tolerance_ms <= 10000 or not 1 <= args.line_window <= 4096:
        parser.error("时差须在 0–10000 ms 内，行距须在 1–4096 内")
    if not math.isfinite(args.conflict_m) or args.conflict_m < 0:
        parser.error("距离阈值须为非负有限数")
    try:
        if args.out.exists():
            parser.error(f"结果目录已存在：{args.out}")
        source = nullcontext(sys.stdin.buffer) if args.input == "-" else open(args.input,"rb")
        with source as stream:
            geo,issues,stats = reconcile(stream, round(args.tolerance_ms*1000),args.line_window,args.conflict_m)
        export(args.out,geo,issues,stats)
    except OSError as exc:
        parser.exit(2,f"无法处理文件：{exc}\n")
    print(json.dumps(stats,ensure_ascii=False,sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
