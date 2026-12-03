#!/usr/bin/env python3
"""Datum Pier — a reproducible station/epoch tidal datum audit."""
import argparse
import base64
import csv
from dataclasses import dataclass
from decimal import Decimal
import hashlib
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

from constraints import diagnose_network

CASE_FORMAT = "datum-pier/case/1"
REPORT_VERSION = 3
LEVELS = {"STND", "MHHW", "MHW", "DTL", "MTL", "MSL", "MLW", "MLLW", "NAVD88", "NGVD29"}
MARK_FIELDS = "station epoch unit mark datum_a height_a datum_b height_b".split()
ZERO = Decimal(0)


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def obj(value, label):
    require(isinstance(value, dict), f"{label} 应为对象")
    return value


def field(mapping, key):
    obj(mapping, key)
    value = mapping.get(key)
    require(isinstance(value, str) and value.strip() and value.strip() == value,
            f"{key} 缺失或不是有效文本")
    return value


def number(value, label):
    raw = str(value)
    require(re.fullmatch(r"[+-]?[0-9]{1,12}(?:\.[0-9]{1,12})?", raw), f"{label} 需要有限十进制数（最多 12 位整数、12 位小数）")
    return Decimal(raw)


def fmt(value):
    return format(value.copy_abs() if value == 0 else value, "f")


def step(spec):
    resolution = number(field(spec, "step_m"), "step_m")
    require(resolution in (Decimal("0.1"), Decimal("0.01"), Decimal("0.001"), Decimal("0.0001")),
            "出版步长仅支持 0.1 / 0.01 / 0.001 / 0.0001 米")
    return resolution


def on_grid(value, resolution):
    require(value % resolution == 0, f"{value} 不符合声明的出版步长 {resolution}")
    return value


def epoch_name(value):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{4}", value) and value[:4] <= value[5:], "基准期应为 YYYY-YYYY")
    return value


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


@dataclass
class Table:
    station: str
    epoch: str
    origin: str
    elevations: dict
    step: Decimal
    source: str

    def pair(self, a, b):
        for name in (a, b):
            require(name in self.elevations, f"该表未列可用高程基准 {name}")
        return self.elevations[b] - self.elevations[a]

    def rounding_radius(self, a, b):
        if a == b:
            return ZERO
        return self.step * (int(a != self.origin) + int(b != self.origin)) / 2


def check_sheet_link(source, station):
    url = urlsplit(source)
    link_station = re.fullmatch(r"/benchmarks/([0-9]{7})\.html", url.path)
    if url.hostname == "tidesandcurrents.noaa.gov" and link_station:
        require(link_station[1] == station, "出版表来源网址中的站号不符")


def sheet_table(raw, spec):
    parser = VisibleText()
    parser.feed(raw.decode("cp1252"))
    page = "".join(parser.parts)
    stations = set(re.findall(r"Station ID:\s*([0-9]{7})\b", page))
    epochs = set(re.findall(r"TIDAL EPOCH:\s*([^\s]+)", page))
    require(len(stations) == len(epochs) == 1, "出版表缺少唯一的站号或历元")
    heading = re.search(r"Elevations of tidal datums referred to [^\r\n]*?\(([A-Z0-9]+)\), in METERS:", page)
    require(heading, "未识别以米出版的基准高程表头")
    origin = heading[1]
    section = page[heading.end():].split("Bench Mark Elevation Information", 1)[0]
    values = {}
    resolution = step(spec)
    for name, value in re.findall(r"\b([A-Z0-9]+)\s*=\s*([^\s]+)", section):
        if name in LEVELS:
            require(name not in values, f"重复的基准 {name}")
            values[name] = on_grid(number(value, name), resolution)
    station = stations.pop()
    source = field(spec, "source")
    check_sheet_link(source, station)
    return Table(station, epoch_name(epochs.pop()), origin, values, resolution, source)


def mdapi_table(raw, spec):
    data = obj(json.loads(raw, parse_float=Decimal), "MDAPI")
    require(field(data, "units") == "meters", "MDAPI 必须明确使用 meters")
    def station_url(url):
        parts = urlsplit(url)
        match = re.fullmatch(r"/mdapi/prod/webapi/stations/([0-9]{7})/datums\.json", parts.path)
        require(parts.scheme == "https" and parts.netloc == "api.tidesandcurrents.noaa.gov" and match,
                "MDAPI 来源须为 NOAA 站点 datums.json 地址")
        stated_units = parse_qs(parts.query, keep_blank_values=True).get("units")
        require(stated_units in (None, ["metric"]), "MDAPI 来源网址声明的单位与 meters 不符")
        return match[1]

    station = station_url(field(data, "self"))
    source = field(spec, "source")
    require(station == station_url(source), "MDAPI 来源站号与响应 self 不一致")
    rows = data.get("datums")
    require(isinstance(rows, list), "MDAPI 缺少 datums 列表")
    values = {}
    seen = set()
    resolution = step(spec)
    for row in rows:
        name = field(row, "name")
        if name not in LEVELS:
            continue
        require(name not in seen, f"重复的基准 {name}")
        seen.add(name)
        value = row.get("value")
        if value is None or str(value).strip() in {"", "N/A"}:
            continue
        level = number(value, name)
        if level in (Decimal("-99999"), Decimal("99999")):
            continue
        values[name] = on_grid(level, resolution)
    return Table(station, epoch_name(field(data, "epoch")), "STND", values, resolution, source)


def read_table(raw, spec):
    kind = field(spec, "kind")
    require(kind in ("sheet", "mdapi"), "reference.kind 应为 sheet 或 mdapi")
    table = (sheet_table if kind == "sheet" else mdapi_table)(raw, spec)
    require(len(table.elevations) >= 2 and table.elevations.get(table.origin) == ZERO,
            "表内需要至少两个基准，且参考面的标高须为零")
    return table


def scope(row, table):
    require(field(row, "station") == table.station, f"跨站或站号错误，应为 {table.station}")
    require(field(row, "epoch") == table.epoch, f"跨期或历元错误，应为 {table.epoch}")
    require(field(row, "unit") == "m", "仅接受明确标为 m 的高程")


def mark_checks(raw, spec, table, version):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    headers = [sorted(MARK_FIELDS)]
    if version >= 3:
        headers.append(sorted(MARK_FIELDS + ["step_m"]))
    require(reader.fieldnames and sorted(reader.fieldnames) in headers, "标石 CSV 列不符")
    source = field(spec, "source")
    check_sheet_link(source, table.station)
    default_step = step(spec)
    rows = []
    seen = set()
    for record in reader:
        item = {"line": reader.line_num, "mark": record.get("mark"), "source": source}
        try:
            require(None not in record, "本行列数多于表头")
            scope(record, table)
            name = field(record, "mark")
            a, b = field(record, "datum_a"), field(record, "datum_b")
            key = (name, tuple(sorted((a, b))))
            require(key not in seen, "同一标石与基准对重复")
            seen.add(key)
            require(a != b, "标石需两个不同基准")
            expected = table.pair(a, b)
            resolution = step(record) if record.get("step_m") else default_step
            if version >= 3:
                item["step_m"] = fmt(resolution)
            ha = on_grid(number(field(record, "height_a"), "height_a"), resolution)
            hb = on_grid(number(field(record, "height_b"), "height_b"), resolution)
            inferred = ha - hb
            residual = inferred - expected
            limit = resolution + table.rounding_radius(a, b)
            item.update(a=a, b=b, height_a_m=fmt(ha), height_b_m=fmt(hb),
                        inferred_rise_m=fmt(inferred), official_rise_m=fmt(expected),
                        residual_m=fmt(residual), rounding_bound_m=fmt(limit))
            require(abs(residual) <= limit, "闭合残差超过出版舍入界")
            item["status"] = "exact" if residual == 0 else "within_rounding"
        except Invalid as error:
            item.update(status="rejected", reason=str(error))
        rows.append(item)
    require(rows, "标石 CSV 没有记录")
    return rows


def common_pairs(table, marks, resolution):
    groups = {}
    for mark in marks:
        if "inferred_rise_m" not in mark:
            continue
        a, b = sorted((mark["a"], mark["b"]), key=lambda datum: (table.elevations[datum], datum))
        inferred = Decimal(mark["inferred_rise_m"])
        if mark["a"] != a:
            inferred = -inferred
        if (a, b) not in groups:
            center = table.pair(a, b)
            radius = table.rounding_radius(a, b)
            groups[a, b] = [(center - radius, center + radius, "出版表")]
        radius = Decimal(mark.get("step_m", resolution))
        groups[a, b].append((inferred - radius, inferred + radius, mark["mark"]))
    results = []
    for (a, b), intervals in sorted(groups.items()):
        lo = max(i[0] for i in intervals)
        hi = min(i[1] for i in intervals)
        results.append(dict(a=a, b=b, lower_m=fmt(lo), upper_m=fmt(hi),
                            lower_sources=[i[2] for i in intervals if i[0] == lo],
                            upper_sources=[i[2] for i in intervals if i[1] == hi],
                            status="feasible" if lo <= hi else "conflict",
                            gap_m=fmt(max(ZERO, lo - hi))))
    return results


def convert(row, table, marks, block):
    scope(row, table)
    a, b = field(row, "from"), field(row, "to")
    source = field(row, "source")
    h = number(field(row, "height"), "height")
    rise = table.pair(a, b)
    require(all(item["status"] != "rejected" for item in marks), "标石审核未通过，整张表的换算暂缓")
    require(not block, block)
    used = [item["mark"] for item in marks if {item["a"], item["b"]} == {a, b}]
    path = []
    if a != b:
        if a != table.origin:
            path.append(dict(start=a, end=table.origin, add_m=fmt(table.elevations[a])))
        if b != table.origin:
            path.append(dict(start=table.origin, end=b, add_m=fmt(-table.elevations[b])))
    return dict(status="converted", source=source, start=a, end=b, input_m=fmt(h), output_m=fmt(h-rise),
                add_m=fmt(-rise), path=path, direct_checks=used)


def content(raw):
    return base64.b64encode(raw).decode("ascii")


def unpack(payload, key):
    return base64.b64decode(field(payload, key), validate=True)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_case(path):
    case = obj(json.loads(path.read_bytes()), "案件")
    require(field(case, "format") == CASE_FORMAT, "未知案件格式")
    def data_for(key):
        spec = obj(case.get(key), key)
        return content((path.parent / field(spec, "file")).read_bytes())
    return dict(case=case, reference=data_for("reference"), marks=data_for("marks"))


def audit(payload, version=REPORT_VERSION):
    case = obj(payload.get("case"), "案件")
    require(field(case, "format") == CASE_FORMAT, "未知案件格式")
    raw_table, raw_marks = unpack(payload, "reference"), unpack(payload, "marks")
    spec, mark_spec = obj(case.get("reference"), "reference"), obj(case.get("marks"), "marks")
    table = read_table(raw_table, spec)
    marks = mark_checks(raw_marks, mark_spec, table, version)
    diagnostics = {}
    block = ""
    if version >= 2:
        pairs = common_pairs(table, marks, step(mark_spec))
        diagnostics["pair_intersections"] = pairs
        if any(pair["status"] == "conflict" for pair in pairs):
            block = "同一基准对的出版表与标石不存在共同可行偏移，整张表的换算暂缓"
    inputs = case.get("observations")
    require(isinstance(inputs, list) and inputs, "至少需要一个观测")
    ids = [field(row, "id") for row in inputs]
    require(len(set(ids)) == len(ids), "观测 ID 必须唯一")
    if version >= 3:
        if block or any(m["status"] == "rejected" for m in marks):
            diagnostics["network"] = dict(status="not_checked", reason="先处理逐石或同对冲突")
        else:
            queries = set()
            for row in inputs:
                try:
                    scope(row, table)
                except Invalid:
                    continue
                a, b = row.get("from"), row.get("to")
                if all(isinstance(n, str) and n in table.elevations for n in (a, b)):
                    queries.add((a, b))
            network = diagnose_network(table, marks, sorted(queries))
            diagnostics["network"] = network
            if network["status"] == "conflict":
                block = "多基准约束环不闭合，整张表的换算暂缓"
    observations = []
    for row in inputs:
        item = {"id": row["id"]}
        try:
            item.update(convert(row, table, marks, block))
        except Invalid as error:
            item.update(status="rejected", reason=str(error))
        observations.append(item)
    ok = all(o["status"] == "converted" for o in observations)
    return dict(status="pass" if ok else "rejected", station=table.station, epoch=table.epoch, unit="m",
                reference=dict(kind=spec["kind"], origin=table.origin, source=table.source, step_m=fmt(table.step),
                               elevations_m={k: fmt(v) for k, v in table.elevations.items()}, sha256=digest(raw_table)),
                mark_file_sha256=digest(raw_marks), marks=marks, observations=observations, **diagnostics)


def make_report(payload, version=REPORT_VERSION):
    return dict(format=f"datum-pier/report/{version}", payload_sha256=digest(canonical(payload)),
                payload=payload, result=audit(payload, version))


def reopen(path):
    saved = obj(json.loads(path.read_bytes()), "报告")
    formats = {f"datum-pier/report/{v}": v for v in range(1, REPORT_VERSION + 1)}
    version = formats.get(field(saved, "format"))
    require(version is not None, "未知报告格式")
    payload = obj(saved.get("payload"), "内嵌材料")
    require(digest(canonical(payload)) == field(saved, "payload_sha256"), "内嵌输入校验失败")
    historical = make_report(payload, version)
    require(canonical(historical["result"]) == canonical(saved.get("result")), "结果与内嵌材料重新运算不一致")
    return historical if version == REPORT_VERSION else make_report(payload)


def display(result):
    ref = result["reference"]
    print(f'{result["station"]}  ·  {result["epoch"]}  ·  {ref["kind"]} / {ref["origin"]}  ·  米')
    print(f'基准来源  {ref["source"]}')
    for m in result["marks"]:
        if "residual_m" in m:
            print(f'  {m["mark"]}  {m["a"]} → {m["b"]}  标石差 {m["inferred_rise_m"]}  表列差 {m["official_rise_m"]}  残差 {m["residual_m"]}  容许 ±{m["rounding_bound_m"]}  {m["status"]}')
        if m["status"] == "rejected":
            print(f'  拒绝标石行 {m["line"]} ({m["mark"]})  {m["reason"]}')
    for pair in result.get("pair_intersections", []):
        direction = f'{pair["a"]} → {pair["b"]}'
        if pair["status"] == "conflict":
            print(f'  {direction}  共同区间为空  下界 {pair["lower_m"]} ({"、".join(pair["lower_sources"])})  上界 {pair["upper_m"]} ({"、".join(pair["upper_sources"])})  缺口 {pair["gap_m"]} m')
        else:
            print(f'  {direction}  共同可行范围 [{pair["lower_m"]}, {pair["upper_m"]}] m')
    network = result.get("network", {})
    if network.get("status") == "conflict":
        print(f'  基准环冲突  各段上界合计 {network["sum_upper_m"]} m，闭合至少差 {network["gap_m"]} m')
        for leg in network["cycle"]:
            source = leg["source"]
            label = source.get("mark", "出版表") + (f'（CSV 行 {source["line"]}）' if "line" in source else "")
            print(f'    {leg["start"]} → {leg["end"]}  高程差上界 {leg["upper_m"]} m  {label}')
    elif network.get("status") == "feasible":
        for span in network["rise_ranges"]:
            nominal_note = "" if span["nominal_inside"] else f'  表列中心 {span["nominal_rise_m"]} m 在共同范围外'
            print(f'  全网约束 {span["start"]} → {span["end"]}  可行升高量 [{span["lower_m"]}, {span["upper_m"]}] m{nominal_note}')
    for row in result["observations"]:
        if row["status"] == "rejected":
            print(f'  {row["id"]}  拒绝  {row["reason"]}')
        else:
            coverage = f'直接核验标石 {len(row["direct_checks"])} 枚' if row["direct_checks"] else "该对无直接标石核验"
            print(f'  {row["id"]}  {row["input_m"]} {row["start"]} → {row["output_m"]} {row["end"]}  {coverage}')
    print("审核通过" if result["status"] == "pass" else "审核有拒绝项")


def save_report(path, report):
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as tmp:
        scratch = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(scratch, path)
        finally:
            scratch.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="按公开站点高程表审核并换算向上的观测高度")
    subs = parser.add_subparsers(dest="cmd", required=True)
    run = subs.add_parser("audit", help="审核案件并导出自包含报告")
    run.add_argument("case", type=Path)
    run.add_argument("--save", type=Path, help="新建 JSON 报告文件")
    replay = subs.add_parser("reopen", help="离线重算 JSON 报告并比对结果")
    replay.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "audit":
            report = make_report(read_case(args.case))
            if args.save:
                save_report(args.save, report)
        else:
            report = reopen(args.report)
            print("已按归档版本核对结果；以下为当前版本重算")
        display(report["result"])
        return 0 if report["result"]["status"] == "pass" else 2
    except (ValueError, OSError, csv.Error, ArithmeticError) as error:
        print(f"无法完成审核：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
