#!/usr/bin/env python3
"""Offline stage/discharge rating review. Python 3.11+ standard library."""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile

D = Decimal
SCHEMA = "rating-reach/1"
INPUT = ("id", "station", "time", "basis", "stage_ft", "measured_cfs", "source")
METHODS = ("expanded_shifted", "expanded_base", "single_offset_log")
COLUMNS = {
    "base": ("INDEP", "DEP", "STOR"),
    "exsa": ("INDEP", "SHIFT", "DEP", "STOR"),
    "corr": ("INDEP", "CORR", "CORRINDEP"),
}


class Reject(ValueError):
    """A single measurement cannot be estimated."""


def number(value):
    try:
        result = D(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"不是数值 {value!r}") from None
    if not result.is_finite() or (result and abs(result.adjusted()) > 100):
        raise ValueError(f"数值超出支持范围 {value!r}")
    return result


def scalar(value):
    return format(value.normalize(), "f") if value else "0"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def timestamp(s):
    check(isinstance(s, str) and bool(re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", s)),
        f"时刻须含时区与秒 {s!r}")
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


@dataclass
class Table:
    x: list
    y: list
    label: str

    def __post_init__(self):
        check(len(self.x) == len(self.y) and len(self.x) >= 2, f"{self.label} 至少需要两个数据点")
        check(all(a < b for a, b in zip(self.x, self.x[1:])), f"{self.label} 横轴须严格递增")

    def evaluate(self, value, offset=None):
        if not self.x[0] <= value <= self.x[-1]:
            raise Reject(f"{self.label}_OUT_OF_RANGE")
        right = bisect_left(self.x, value)
        left = right if self.x[right] == value else right - 1
        a, b = self.x[left], self.x[right]
        u, v = self.y[left], self.y[right]
        if left == right:
            weight, y = D(0), u
        elif offset is None:
            weight = (value - a) / (b - a)
            y = u + weight * (v - u)
        else:
            weight = ((value-offset)/(a-offset)).ln() / ((b-offset)/(a-offset)).ln()
            y = u * ((v/u).ln() * weight).exp()
        segment = {"rows": [left+1, right+1], "x": [scalar(a), scalar(b)],
                   "y": [scalar(u), scalar(v)], "weight": scalar(weight)}
        return y, segment


def read_rdb(raw, station, kind):
    comments, data = [], []
    for line in raw.decode("utf-8-sig").splitlines():
        if line.startswith("#"):
            comments.append(line)
        elif line.strip():
            data.append(line)
    header = "\n".join(comments)
    def field(pattern, description):
        m = re.search(pattern, header, re.MULTILINE)
        check(bool(m), f"RDB 缺少 {description}")
        return m.group(1).strip()

    site = field(r'^# //STATION AGENCY="USGS\s*" NUMBER="([^"]+)"', "USGS 站号")
    check(site == station, f"RDB 站号 {site} 与清单 {station} 不同")
    rating_id = field(r'^# //RATING ID="([^"]+)"', "率定编号")
    check(re.search(r'^# //PARAMETER CODE="00060"', header, re.MULTILINE), "RDB 需要 00060 流量参数")
    if kind == "corr":
        check('LABEL="Gage height (ft)"' in header, "修正表单位须为 ft")
    else:
        check('TYPE="STGQ"' in header and 'PARAMETER="Gage height (ft)"' in header
              and 'PARAMETER="Discharge (ft^3/s)"' in header, "只支持 ft → ft³/s 的 STGQ 表")
    columns = COLUMNS[kind]
    check(len(data) >= 4 and tuple(data[0].split("\t")) == columns,
          f"表型需要 {kind} 的列 {','.join(columns)}")
    check(len(data[1].split("\t")) == len(columns) and all(
        re.fullmatch(r"\d+[NS]", f, re.I) for f in data[1].split("\t")), "RDB 类型行无效")
    parsed = []
    for i, line in enumerate(data[2:], 1):
        cells = line.split("\t")
        # Some RDB writers omit the trailing empty STOR field.
        if len(cells) == len(columns)-1 and columns[-1] == "STOR":
            cells.append("")
        check(len(cells) == len(columns), f"RDB 数据行 {i} 列数错误")
        row = {col: cell if col == "STOR" else number(cell) for col, cell in zip(columns, cells)}
        if kind == "corr":
            check(abs(row["INDEP"] + row["CORR"] - row["CORRINDEP"]) <= D(".000001"),
                  f"CORRINDEP 在数据行 {i} 与水位加修正不符")
        else:
            check(row["STOR"].strip() in ("", "*") and row["DEP"] >= 0, f"RDB 数据行 {i} 标记或流量无效")
        parsed.append(row)
    return header, rating_id, parsed


@dataclass
class Period:
    cfg: dict
    start: datetime
    end: datetime
    rating_id: str
    rating: Table
    correction: Table | None
    shift: Table | Decimal | None
    included_shift: Table | None
    offset: Decimal | None


def prepare(cfg, station, read_asset):
    required = {"id", "start", "end", "basis", "rating", "method", "source"}
    check(isinstance(cfg, dict) and required <= cfg.keys()
          and not cfg.keys() - required - {"stage_correction", "rating_shift"}, "时段字段缺漏或未知")
    check(all(isinstance(cfg[k], str) and cfg[k].strip() for k in required), "时段说明须为非空文本")
    start, end = timestamp(cfg["start"]), timestamp(cfg["end"])
    check(start < end, "时段结束须晚于开始")
    mode, basis = cfg["method"], cfg["basis"]
    check(mode in METHODS, "未知率定算法")
    check(basis in ("gage_height", "sensor_raw"), "未知水位基准")
    check((basis == "sensor_raw") == ("stage_correction" in cfg),
          "sensor_raw 需明确仪器修正表；gage_height 不得再加仪器修正")
    shifted = mode == "expanded_shifted"
    check(shifted == ("rating_shift" not in cfg), "exsa 已含水力偏移；base 必须显式提供 rating_shift")
    header, rid, rows = read_rdb(read_asset(cfg["rating"]), station, "exsa" if shifted else "base")
    x = [r["INDEP"] for r in rows]
    rating = Table(x, [r["DEP"] for r in rows], "RATING")
    check(all(a <= b for a, b in zip(rating.y, rating.y[1:])), "只支持非递减流量表")
    offset, corr, shift, included = None, None, None, None
    if mode == "single_offset_log":
        offsets = re.findall(r'^# //RATING OFFSET(\d+)=(\S+)\s*$', header, re.MULTILINE)
        check('EXPANSION="logarithmic"' in header and len(offsets) == 1 and offsets[0][0] == '1'
              and all(r["STOR"].strip() == "*" for r in rows), "需要单一 OFFSET1 的对数固定点表")
        offset = number(offsets[0][1])
        check(x[0] > offset and min(rating.y) > 0, "对数的水位减偏置及流量须为正")
    else:
        check(max(b-a for a,b in zip(x,x[1:])) <= D(".01"), "稀疏固定点不能用密集表算法；相邻间距须 ≤ 0.01 ft")
    if shifted:
        included = Table(x, [r["SHIFT"] for r in rows], "INCLUDED_SHIFT")
    else:
        control = cfg["rating_shift"]
        if isinstance(control, list):
            check(all(isinstance(p, list) and len(p) == 2 for p in control), "rating_shift 需要 [水位,偏移] 对")
            shift = Table([number(p[0]) for p in control], [number(p[1]) for p in control], "SHIFT")
        else:
            shift = number(control)
    if "stage_correction" in cfg:
        _, corr_id, control = read_rdb(read_asset(cfg["stage_correction"]), station, "corr")
        check(corr_id == rid, "率定表与修正表的版本编号不同")
        corr = Table([r["INDEP"] for r in control], [r["CORR"] for r in control], "CORRECTION")
        check(max(b-a for a,b in zip(corr.x,corr.x[1:])) <= D(".01"), "仪器校正表缺失密集行")
    return Period(cfg, start, end, rid, rating, corr, shift, included, offset)


class Review:
    def __init__(self, path, obs_path):
        raw = path.read_bytes()
        self.config = json.loads(raw)
        cfg = self.config
        check(isinstance(cfg, dict) and set(cfg) == {"schema", "station", "periods"}
              and cfg["schema"] == SCHEMA, "清单格式需要 rating-reach/1")
        self.station = cfg["station"]
        check(isinstance(self.station, str) and re.fullmatch(r"\d{8,15}", self.station), "无效 USGS 站号")
        self.hashes = {"manifest": digest(raw), "rdb": {}}
        self.protected = {path.resolve(), obs_path.resolve()}
        assets = {}
        def read_asset(name):
            check(isinstance(name, str) and name.strip(), "RDB 路径为空")
            asset = (path.parent/name).resolve()
            if name not in assets:
                assets[name] = asset.read_bytes()
                self.protected.add(asset)
                self.hashes["rdb"][name] = digest(assets[name])
            return assets[name]
        check(isinstance(cfg["periods"], list) and cfg["periods"], "清单至少须有一个时段")
        self.periods = sorted((prepare(period, self.station, read_asset) for period in cfg["periods"]),
                              key=lambda p: p.start)
        check(len({p.cfg['id'] for p in self.periods}) == len(self.periods), "时段编号重复")
        check(all(a.end <= b.start for a,b in zip(self.periods,self.periods[1:])), "时段冲突")
        raw = obs_path.read_bytes()
        self.hashes["measurements"] = digest(raw)
        observations = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        check(observations.fieldnames and len(observations.fieldnames) == len(INPUT)
              and set(observations.fieldnames) == set(INPUT), f"测次 CSV 需要列 {','.join(INPUT)}")
        self.rows = []
        seen = set()
        for obs in observations:
            check(None not in obs and None not in obs.values(), "CSV 行列数错误")
            check(bool(obs["id"].strip()) and obs["id"] not in seen, "测次 id 须非空且唯一")
            seen.add(obs["id"])
            self.rows.append(self.assess(obs))
        check(self.rows, "测次 CSV 为空")

    def assess(self, obs):
        result = {"input": obs}
        try:
            if obs["station"] != self.station:
                raise Reject("STATION_MISMATCH")
            try:
                when = timestamp(obs["time"])
            except ValueError:
                raise Reject("INVALID_TIME") from None
            period = next((p for p in self.periods if p.start <= when < p.end), None)
            if not period:
                raise Reject("NO_PERIOD")
            cfg = period.cfg
            result["period"] = cfg["id"]
            if cfg["basis"] != obs["basis"]:
                raise Reject("STAGE_BASIS_MISMATCH")
            try:
                raw, measured = number(obs["stage_ft"]), number(obs["measured_cfs"])
            except ValueError:
                raise Reject("INVALID_NUMBER") from None
            if measured < 0:
                raise Reject("NEGATIVE_DISCHARGE")
            if not obs["source"].strip():
                raise Reject("MISSING_SOURCE")
            trace = result["trace"] = {}
            correction = D(0)
            if period.correction:
                correction, trace["stage_correction_segment"] = period.correction.evaluate(raw)
            height = raw + correction
            trace.update(stage_correction_ft=scalar(correction), gage_height_ft=scalar(height))
            lookup = height
            if period.included_shift is None:
                if isinstance(period.shift, Table):
                    shift, trace["hydraulic_shift_segment"] = period.shift.evaluate(height)
                else:
                    shift = period.shift
                lookup += shift
                trace["hydraulic_shift_applied_ft"] = scalar(shift)
            trace["lookup_stage_ft"] = scalar(lookup)
            predicted, trace["rating_segment"] = period.rating.evaluate(lookup, period.offset)
            if period.included_shift is not None:
                included, _ = period.included_shift.evaluate(height)
                trace["shift_in_table_ft"] = scalar(included)
            residual = measured - predicted
            result.update(status="OK", predicted_cfs=scalar(predicted), residual_cfs=scalar(residual),
                          residual_pct=scalar(100*residual/measured) if measured else None,
                          percent_status="OK" if measured else "ZERO_MEASURED")
        except Reject as e:
            result.update(status="REJECTED", reason=str(e))
        return result

    def ledger(self):
        return {"schema": SCHEMA, "station": self.station, "input_sha256": self.hashes,
                "periods": [dict(p.cfg, rating_id=p.rating_id,
                                 log_offset_ft=scalar(p.offset) if p.offset is not None else None)
                            for p in self.periods],
                "counts": dict(Counter(r.get("reason","OK") for r in self.rows)), "rows": self.rows}


def save(path, data, protected):
    check(path.resolve() not in protected, "输出路径与输入文件冲突")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        target = Path(tmp.name)
        try:
            tmp.write(data.encode("utf-8"))
            tmp.flush()
            tmp.close()
            target.replace(path)
        finally:
            target.unlink(missing_ok=True)


def export_csv(ledger):
    buffer = io.StringIO(newline="")
    fields = (*INPUT, "status", "reason", "period", "stage_correction_ft", "gage_height_ft",
              "hydraulic_shift_applied_ft","shift_in_table_ft", "lookup_stage_ft",
              "predicted_cfs", "residual_cfs", "residual_pct", "percent_status")
    writer = csv.DictWriter(buffer, fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in ledger["rows"]:
        writer.writerow({**row["input"], **row, **row.get("trace", {})})
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description="逐测核查分时段率定、水位修正和带符号残差")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd, desc in [("run","计算并保存 JSON 账本"), ("verify","读取原件，逐项复算已有账本")]:
        p = sub.add_parser(cmd, help=desc)
        p.add_argument("manifest", type=Path)
        p.add_argument("measurements", type=Path)
        p.add_argument("ledger", type=Path)
    p = sub.add_parser("csv", help="从已有账本导出逐行表格")
    p.add_argument("ledger", type=Path)
    p.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "csv":
            ledger = json.loads(args.ledger.read_text())
            check(ledger["schema"] == SCHEMA, "未知账本格式")
            save(args.output, export_csv(ledger), {args.ledger.resolve()})
            print(f"已导出 {len(ledger['rows'])} 行 → {args.output}")
        else:
            review = Review(args.manifest, args.measurements)
            ledger = review.ledger()
            if args.command == "verify":
                check(json.loads(args.ledger.read_bytes()) == ledger, "账本与输入重算结果不同")
                print("逐项复算一致", end=" · ")
            else:
                save(args.ledger, dump(ledger), review.protected)
            print(f"{len(review.rows)} 次测流 · {ledger['counts']}")
        return 0
    except (ArithmeticError, OSError, ValueError, TypeError, KeyError, csv.Error) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
