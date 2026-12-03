"""Offline COMTRADE 1999 ASCII record-clock audit. All intervals use exact µs."""
import argparse
import bisect
import csv
import io
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from pathlib import Path

MICROS = 1_000_000


class FormatError(ValueError):
    pass


def uint(value, where):
    if not re.fullmatch(r"[0-9]+", value):
        raise FormatError(f"{where} 需要非负整数，读到 {value!r}")
    return int(value)


def decimal(value, where):
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", value):
        raise FormatError(f"{where} 需要有限十进制数，读到 {value!r}")
    return Fraction(value)


def utc_free_date(parts, where):
    if len(parts) != 2:
        raise FormatError(f"{where} 需要日期、时间两列")
    value = ",".join(parts)
    for fmt in ("%d/%m/%Y,%H:%M:%S.%f", "%d/%m/%Y,%H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise FormatError(f"{where} 无效日期或时刻 {value!r}（日/月/年，最多六位小数秒）")


@dataclass
class Config:
    station: str
    device: str
    channels: int
    start: datetime
    trigger: datetime
    multiplier: Fraction
    rates: list
    ends: list
    anchors: list

    def infer(self, number):
        i = bisect.bisect_left(self.ends, number)
        if i == len(self.ends):
            return None, None
        if not self.rates[i]:
            return i + 1, None
        prev_number = self.ends[i - 1] if i else 1
        return i + 1, self.anchors[i] + (number - prev_number) * MICROS / self.rates[i]


def read_cfg(handle):
    reader = csv.reader(handle, strict=True)

    def take(count=None):
        fields = next(reader, None)
        if fields is None:
            raise FormatError(f"CFG:{reader.line_num + 1} 意外结束")
        if count is not None and len(fields) != count:
            raise FormatError(f"CFG:{reader.line_num} 需要 {count} 列，读到 {len(fields)}")
        return [s.strip() for s in fields]

    station, device, revision = take(3)
    if revision != "1999":
        raise FormatError("CFG:1 仅支持 1999 版")
    total, analog, digital = take(3)
    count = uint(total, "CFG:2 总通道数")
    if not re.fullmatch(r"[0-9]+A", analog) or not re.fullmatch(r"[0-9]+D", digital):
        raise FormatError("CFG:2 需要模拟与数字通道计数 A/D")
    a, d = int(analog[:-1]), int(digital[:-1])
    if count != a + d:
        raise FormatError("CFG:2 两类通道数与总数不符")
    for width, length in ((13, a), (5, d)):
        for _ in range(length):
            take(width)
    decimal(take(1)[0], f"CFG:{reader.line_num} 名义频率")
    declared = uint(take(1)[0], f"CFG:{reader.line_num} 采样段数")
    rates, ends, anchors = [], [], []
    anchor = Fraction(0)
    for i in range(max(declared, 1)):
        hz, end = take(2)
        where = f"CFG:{reader.line_num}"
        rate = decimal(hz, where + " 采样率")
        last = uint(end, where + " 末样号")
        if last <= (ends[-1] if ends else 0):
            raise FormatError(where + " 末样号必须为正且递增")
        if rate < 0 or (rate == 0 and declared > 1) or (declared == 0 and rate):
            raise FormatError(where + " 未知速率限单一 0,末样号 段，nrates=0 要求速率为零")
        anchors.append(anchor)
        if rate:
            anchor += (last - (ends[-1] if i else 1)) * MICROS / rate
        rates.append(rate)
        ends.append(last)
    start = utc_free_date(take(2), f"CFG:{reader.line_num}")
    trigger = utc_free_date(take(2), f"CFG:{reader.line_num}")
    if take(1)[0].upper() != "ASCII":
        raise FormatError(f"CFG:{reader.line_num} 仅支持 ASCII DAT")
    mult = decimal(take(1)[0], f"CFG:{reader.line_num} TIMEMULT")
    if mult <= 0:
        raise FormatError(f"CFG:{reader.line_num} TIMEMULT 必须为正")
    if any(any(s.strip() for s in row) for row in reader):
        raise FormatError("CFG 含本工具不支持的附加配置行")
    return Config(station, device, count, start, trigger, mult, rates, ends, anchors)


def dat_lines(handle):
    """Accept one DOS end marker and verify that it really ends the file."""
    ended = False
    for physical, line in enumerate(handle,1):
        if ended:
            if line.strip(' \t\r\n'):
                raise FormatError(f"DAT:{physical} SUB 结束标志后仍有内容")
            continue
        prefix, mark, tail = line.partition('\x1a')
        if mark:
            if tail.strip(' \t\r\n'):
                raise FormatError(f"DAT:{physical} SUB 结束标志后仍有内容")
            ended = True
            if not prefix.strip():
                continue
        yield prefix


def read_dat(handle, channels):
    rows = []
    reader = csv.reader(dat_lines(handle), strict=True)
    for fields in reader:
        line = reader.line_num
        if len(fields) != 2 + channels:
            raise FormatError(f"DAT:{line} 应有 {2 + channels} 列，读到 {len(fields)}")
        number = uint(fields[0].strip(), f"DAT:{line} 样号")
        if not number:
            raise FormatError(f"DAT:{line} 样号从 1 开始")
        raw = fields[1].strip()
        rows.append((line, number, uint(raw, f"DAT:{line} 时间戳") if raw else None))
    if not rows:
        raise FormatError("DAT 没有数据行")
    return rows


def missing_ranges(numbers, end):
    missing = []
    following = 1
    for number in sorted(n for n in numbers if n <= end):
        if number > following:
            missing.append([following, number - 1])
        following = number + 1
    if following <= end:
        missing.append([following, end])
    return missing


def exact(value):
    return None if value is None else str(value)


def audit(cfg, data, tolerance=None):
    tol = cfg.multiplier / 2 if tolerance is None else tolerance
    if tol < 0:
        raise FormatError("容差必须非负")
    offset = (cfg.start - cfg.trigger) // (datetime.resolution)
    only_zeros = (len({n for _, n, raw in data if raw == 0}) > 1
                  and not any(raw for _, _, raw in data))
    seen = set()
    rows = []
    prior_n, prior_recorded = 0, None
    event_counts = Counter()
    for line, n, raw in data:
        flags = []
        if n > prior_n + 1:
            flags.append("forward_jump")
        if n < prior_n:
            flags.append("sample_reversal")
        if n in seen:
            flags.append("duplicate_sample")
        seg, estimate = cfg.infer(n)
        if seg is None:
            flags.append("outside_cfg")
        reason = "blank" if raw is None else "ambiguous_zero_column" if only_zeros else "recorded"
        recorded = raw * cfg.multiplier if reason == "recorded" else None
        delta = recorded - estimate if recorded is not None and estimate is not None else None
        if delta is not None and abs(delta) > tol:
            flags.append("residual_exceeds")
        if recorded is not None:
            if prior_recorded is not None and recorded < prior_recorded:
                flags.append("timestamp_reversal")
            prior_recorded = recorded
        rows.append(dict(line=line, sample=n, segment=seg, tick=raw, stamp_state=reason,
                         inferred_us=exact(estimate), recorded_us=exact(recorded),
                         residual_us=exact(delta),
                         inferred_trigger_us=exact(None if estimate is None else estimate + offset),
                         recorded_trigger_us=exact(None if recorded is None else recorded + offset),
                         flags=flags))
        event_counts.update(flags)
        prior_n = n
        seen.add(n)
    missing = missing_ranges(seen, cfg.ends[-1])
    boundaries = []
    endpoints = {n for end in cfg.ends[:-1] for n in (end, end+1)}
    witnesses = {n: [] for n in endpoints}
    for row in rows:
        if row['sample'] in endpoints:
            witnesses[row['sample']].append({k:row[k] for k in
                ('line','stamp_state','recorded_us','residual_us','flags')})
    for i, end in enumerate(cfg.ends[:-1]):
        boundaries.append(dict(from_segment=i + 1, last_sample=end,
                               last_inferred_us=exact(cfg.infer(end)[1]),
                               next_sample=end + 1, next_inferred_us=exact(cfg.infer(end + 1)[1]),
                               last_observations=witnesses[end], next_observations=witnesses[end+1]))
    return dict(station=cfg.station, device=cfg.device, start=cfg.start.isoformat(),
                trigger=cfg.trigger.isoformat(), start_minus_trigger_us=offset,
                timemult_us=exact(cfg.multiplier), tolerance_us=exact(tol),
                rates=[dict(hz=exact(r), end_sample=n) for r, n in zip(cfg.rates, cfg.ends)],
                boundaries=boundaries, missing_ranges=missing, flags=dict(event_counts),
                comparable=sum(r["residual_us"] is not None for r in rows),
                first_excess=next((r for r in rows if "residual_exceeds" in r["flags"]), None),
                rows=rows)


def render(result, form, handle):
    rows = result["rows"]
    if form == "json":
        json.dump(result, handle, ensure_ascii=False, indent=2)
        print(file=handle)
        return
    if form == "csv":
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "flags": "|".join(row["flags"])})
        return
    print(f'录波分段时标簿  {result["station"]} / {result["device"]}', file=handle)
    print(f'首样−触发 {result["start_minus_trigger_us"]} µs  |  '
          f'TIMEMULT {result["timemult_us"]} µs/tick  |  容差 ±{result["tolerance_us"]} µs', file=handle)
    print(f'可比 {result["comparable"]}/{len(rows)} 行  |  缺样区间 {result["missing_ranges"]}', file=handle)
    for boundary in result["boundaries"]:
        print("换段  #{last_sample} ({last_inferred_us} µs) → #{next_sample} ({next_inferred_us} µs)".format(**boundary), file=handle)
        for label, side in (("末样","last_observations"),("首样","next_observations")):
            evidence = boundary[side]
            if not evidence:
                print(f"  {label}缺号", file=handle)
            for item in evidence:
                print(f"  {label} DAT:{item['line']} {item['stamp_state']} 记录 {item['recorded_us']} µs"
                      f" / 残差 {item['residual_us']} µs", file=handle)
    excess = result["first_excess"]
    print("首次超限  " + (f'DAT:{excess["line"]} 样号 {excess["sample"]}，残差 {excess["residual_us"]} µs'
                       if excess else "无可判定的超限行"), file=handle)
    print("DAT行 样号 段 tick 推定µs 记录µs 残差µs 推定距触发µs 记录距触发µs 时间戳状态 / 标记", file=handle)
    for row in rows:
        values = [str(v) if v is not None else "·" for k, v in row.items() if k not in ("stamp_state", "flags")]
        print(*values, row["stamp_state"], ",".join(row["flags"]) or "—", file=handle)


def partner(cfg):
    exact_name = cfg.with_suffix(".dat")
    if exact_name.is_file():
        return exact_name
    candidates = [p for p in cfg.parent.iterdir() if p.is_file() and p.stem == cfg.stem and p.suffix.lower() == ".dat"]
    if len(candidates) != 1:
        raise FormatError("找不到唯一的同名 DAT，请用 --dat 指定")
    return candidates[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description="离线核查 COMTRADE 1999 CFG / ASCII DAT 的两套样点时钟，结果写到标准输出")
    parser.add_argument("cfg", type=Path)
    parser.add_argument("--dat", type=Path, help="DAT 路径，默认按 CFG 同名寻找")
    parser.add_argument("--encoding", default="utf-8-sig", help="输入文件编码，默认 UTF-8（兼容 BOM）")
    parser.add_argument("--tolerance-us", help="覆盖半个 TIMEMULT 的默认容差，单位微秒")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    args = parser.parse_args(argv)
    try:
        tolerance = None if args.tolerance_us is None else decimal(args.tolerance_us, "容差")
        with args.cfg.open(encoding=args.encoding, newline="") as handle:
            cfg = read_cfg(handle)
        with (args.dat or partner(args.cfg)).open(encoding=args.encoding, newline="") as handle:
            rows = read_dat(handle, cfg.channels)
        render(audit(cfg, rows, tolerance), args.format, sys.stdout)
    except (ValueError, LookupError, OSError, csv.Error) as error:
        print(f"输入错误：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
