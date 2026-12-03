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
import shlex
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
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except OverflowError:
        raise ValueError(f"时刻超出 UTC 表示范围 {s!r}") from None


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
        check(re.search(r'^# //RATING ID="[^"]+"[^\n]*\bTYPE="STGQ"', header, re.MULTILINE),
              "只支持 STGQ 表")
        for axis, expected in (("INDEP", "Gage height (ft)"), ("DEP", "Discharge (ft^3/s)")):
            lines = re.findall(rf"^# //RATING_{axis}\b(.*)$", header, re.MULTILINE)
            check(len(lines) == 1, f"RATING_{axis} 轴声明缺失或重复")
            values = [token.removeprefix("PARAMETER=") for token in shlex.split(lines[0])
                      if token.startswith("PARAMETER=")]
            check(values == [expected], f"RATING_{axis} 需要唯一物理量 {expected}")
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
    retrieved: list

    def predict(self, raw, trace):
        """Compute flow from a stage using exactly the selected period's transformations."""
        correction = D(0)
        if self.correction:
            correction, trace["stage_correction_segment"] = self.correction.evaluate(raw)
        height = raw + correction
        trace.update(stage_correction_ft=scalar(correction), gage_height_ft=scalar(height))
        lookup = height
        if self.included_shift is None:
            if isinstance(self.shift, Table):
                shift, trace["hydraulic_shift_segment"] = self.shift.evaluate(height)
            else:
                shift = self.shift
            lookup += shift
            trace["hydraulic_shift_applied_ft"] = scalar(shift)
        trace["lookup_stage_ft"] = scalar(lookup)
        predicted, trace["rating_segment"] = self.rating.evaluate(lookup, self.offset)
        if self.included_shift is not None:
            included, _ = self.included_shift.evaluate(height)
            trace["shift_in_table_ft"] = scalar(included)
        return predicted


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
    retrieved = [line.partition(":")[2].strip() for line in header.splitlines()
                 if line.startswith("# //RETRIEVED:")]
    return Period(cfg, start, end, rid, rating, corr, shift, included, offset, retrieved)


class Manifest:
    def __init__(self, path):
        raw = path.read_bytes()
        self.config = json.loads(raw)
        cfg = self.config
        check(isinstance(cfg, dict) and set(cfg) == {"schema", "station", "periods"}
              and cfg["schema"] == SCHEMA, "清单格式需要 rating-reach/1")
        self.station = cfg["station"]
        check(isinstance(self.station, str) and re.fullmatch(r"\d{8,15}", self.station), "无效 USGS 站号")
        self.hashes = {"manifest": digest(raw), "rdb": {}}
        self.protected = {path.resolve()}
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


    def active(self, when):
        return next((p for p in self.periods if p.start <= when < p.end), None)


class Review(Manifest):
    def __init__(self, path, obs_path):
        super().__init__(path)
        self.protected.add(obs_path.resolve())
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
            period = self.active(when)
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
            predicted = period.predict(raw, trace)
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


COMPARE_SCHEMA = "rating-reach/table-comparison/1"
GRID_FIELDS = ("stage_ft", "status", "reason", "exsa_cfs", "base_cfs", "base_minus_exsa_cfs",
               "exsa_shift_ft", "applied_shift_ft", "base_lookup_ft")


def compare_tables(exsa_archive, base_archive, at):
    when = timestamp(at)
    check(exsa_archive.station == base_archive.station, "对照须使用同站清单")
    exsa, base = exsa_archive.active(when), base_archive.active(when)
    check(exsa and base, "比较时刻未被两份清单共同覆盖")
    check(exsa.cfg["method"] == "expanded_shifted" and base.cfg["method"] != "expanded_shifted",
          "顺序应为已移位 exsa 与显式偏移的 base")
    check(exsa.cfg["basis"] == base.cfg["basis"] == "gage_height", "对照横轴须为测站水位 gage_height")
    check(exsa.rating_id == base.rating_id, "对照表率定编号不同")
    check(len(exsa.retrieved) == 1 and exsa.retrieved[0] and exsa.retrieved == base.retrieved,
          "需要两张原表各含相同且唯一的 RETRIEVED 快照标识")

    rows, ranges = [], []
    peak, peak_abs, peak_ties, total_abs, matched = None, None, 0, D(0), 0
    for i, stage in enumerate(exsa.rating.x):
        trace = {}
        published = exsa.rating.y[i]
        row = {"stage_ft": scalar(stage), "exsa_cfs": scalar(published),
               "exsa_shift_ft": scalar(exsa.included_shift.y[i])}
        try:
            calculated = base.predict(stage, trace)
        except Reject as exc:
            row.update(status="OUTSIDE_COMMON_GRID", reason=str(exc))
        else:
            delta = calculated - published
            absolute = abs(delta)
            if peak_abs is None or absolute > peak_abs:
                peak_abs = absolute
                peak = {"stage_ft": scalar(stage), "absolute_cfs": scalar(absolute),
                        "base_minus_exsa_cfs": scalar(delta)}
                peak_ties = 1
            elif absolute == peak_abs:
                peak_ties += 1
            if not rows or rows[-1]["status"] != "OK":
                ranges.append({"first_ft": scalar(stage), "count": 0})
            ranges[-1].update(last_ft=scalar(stage), count=ranges[-1]["count"]+1)
            matched += 1
            total_abs += absolute
            row.update(status="OK", base_cfs=scalar(calculated), base_minus_exsa_cfs=scalar(delta))
        if "hydraulic_shift_applied_ft" in trace:
            row["applied_shift_ft"] = trace["hydraulic_shift_applied_ft"]
        if "lookup_stage_ft" in trace:
            row["base_lookup_ft"] = trace["lookup_stage_ft"]
        rows.append(row)
    summary = {"exsa_nodes": len(rows), "matched_nodes": matched, "outside_nodes": len(rows)-matched,
               "common_node_ranges": ranges, "max_absolute": peak, "max_tie_count": peak_ties,
               "mean_absolute_cfs": scalar(total_abs/matched) if matched else None}
    return {"schema": COMPARE_SCHEMA, "station": exsa_archive.station, "at": at,
            "rating_id": exsa.rating_id, "retrieved_header": exsa.retrieved[0],
            "grid": "published_exsa_nodes", "difference": "base_minus_exsa_cfs",
            "inputs": {"exsa": {"period": exsa.cfg, "sha256": exsa_archive.hashes},
                       "base": {"period": base.cfg, "sha256": base_archive.hashes}},
            "summary": summary, "rows": rows}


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
    if ledger["schema"] == COMPARE_SCHEMA:
        writer = csv.DictWriter(buffer, GRID_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ledger["rows"])
        return buffer.getvalue()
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
    p = sub.add_parser("compare", help="按同快照 exsa 的原始水位节点比较两种率定")
    p.add_argument("exsa_manifest", type=Path)
    p.add_argument("base_manifest", type=Path)
    p.add_argument("at", help="含时区的适用时刻")
    p.add_argument("output", type=Path)
    p = sub.add_parser("csv", help="从已有账本导出逐行表格")
    p.add_argument("ledger", type=Path)
    p.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "csv":
            ledger = json.loads(args.ledger.read_text())
            check(ledger["schema"] in (SCHEMA, COMPARE_SCHEMA), "未知账本格式")
            save(args.output, export_csv(ledger), {args.ledger.resolve()})
            print(f"已导出 {len(ledger['rows'])} 行 → {args.output}")
        elif args.command == "compare":
            exsa, base = Manifest(args.exsa_manifest), Manifest(args.base_manifest)
            result = compare_tables(exsa, base, args.at)
            save(args.output, dump(result), exsa.protected | base.protected)
            summary = result["summary"]
            print(f"共同水位节点 {summary['matched_nodes']}/{summary['exsa_nodes']} · "
                  f"最大绝对差 {summary['max_absolute']}")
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
