"""Input, measurement bounds, and local purchasing rules."""
import bisect
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from geometry import interval, length


SIDES = ("left", "right")
HEADER = ("series", "maker", "model", "sku", "length_mm")
EPS = 1e-9


class JobError(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise JobError(f"重复 JSON 字段 {key}")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        return json.load(source, object_pairs_hook=unique_object)


def fields(obj, names, where):
    if not isinstance(obj, dict):
        raise JobError(f"{where} 需要一个对象")
    missing = set(names) - obj.keys()
    unknown = obj.keys() - set(names)
    if missing:
        raise JobError(f"{where} 缺少 {', '.join(sorted(missing))}")
    if unknown:
        raise JobError(f"{where} 含未知字段 {', '.join(sorted(unknown))}")


def label(value, where):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise JobError(f"{where} 需要非空单行文本")
    return value.strip()


def number(value, where):
    if type(value) not in (int, float) or not 0 <= value <= 20000 or not math.isfinite(value):
        raise JobError(f"{where} 需要 0 至 20000 间有限毫米数")
    return float(value)


def measure(value, where):
    tolerance = 0
    if isinstance(value, dict):
        fields(value, ("value", "plus_minus"), where)
        tolerance = number(value["plus_minus"], where + ".plus_minus")
        value = value["value"]
    center = number(value, where)
    if center - tolerance <= 0:
        raise JobError(f"{where} 的下限必须大于 0 mm")
    return center, (center - tolerance, center + tolerance)


def whole(value, low, high, where):
    if type(value) is not int or not low <= value <= high:
        raise JobError(f"{where} 需要 {low} 至 {high} 的整数")
    return value


def load_stock(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(HEADER):
            raise JobError("目录 CSV 需要列 " + ",".join(HEADER))
        result, by_series, sizes = {}, {}, set()
        for row in reader:
            where = f"目录 CSV 行 {reader.line_num}"
            if None in row:
                raise JobError(f"{where} 有多余列")
            item = {key: label(row[key], f"{where} {key}") for key in HEADER}
            sku, series = item["sku"], item["series"]
            try:
                size = number(float(item["length_mm"]), f"{where} length_mm")
            except ValueError as exc:
                raise JobError(f"{where} 的 length_mm 不是有效规格") from exc
            if not size or sku in result or (series, size) in sizes:
                raise JobError(f"{where} SKU {sku} 重复或系列长度无效/重复")
            identity = (item["maker"], item["model"])
            previous = by_series.setdefault(series, identity)
            if identity != previous:
                raise JobError(f"{where} 一个 series 必须对应同一厂商、型号及表面处理")
            sizes.add((series, size))
            item["length_mm"] = size
            result[sku] = item
    if not result:
        raise JobError("目录 CSV 没有可购规格")
    return result


def choose_stock(items, low, high, nominal, short, long):
    """Find each SKU whose nearest-size interval touches the measured interval."""
    sizes = [item["length_mm"] for item in items]
    midpoints = [(a + b) / 2 for a, b in zip(sizes, sizes[1:])]
    first = bisect.bisect_left(midpoints, low - EPS)
    last = bisect.bisect_right(midpoints, high + EPS)
    nearest = [item["sku"] for item in items[first:last + 1]]
    applicable = [item["sku"] for item in items
                  if item["length_mm"] >= high - short - EPS and item["length_mm"] <= low + long + EPS]
    suggested = nearest[0] if len(nearest) == 1 and nearest[0] in applicable else None
    status = "suggested" if suggested else ("review" if applicable else "unavailable")
    # Keep a local diagnostic when the entire catalogue is far from the target.
    reported_skus = set(nearest) | set(applicable)
    details = [dict(item, delta_mm=item["length_mm"] - nominal,
                    short_worst_mm=max(0, high - item["length_mm"]),
                    long_worst_mm=max(0, item["length_mm"] - low))
               for item in items if item["sku"] in reported_skus]
    return dict(status=status, nearest_skus=nearest, eligible_skus=applicable,
                suggested_sku=suggested, stock=details)


def plan(job, stock):
    info = ("job", "rim", "hub", "nipple", "measured_by", "layout", "erd_reference", "bore_correction")
    fields(job, (*info, "rim_holes", "hub_holes", "erd_mm", "fit_mm", *SIDES), "工单")
    for key in info:
        label(job[key], key)
    conventions = {"layout": ("equal-j-bend-centered",), "erd_reference": ("spoke-end",),
                   "bore_correction": ("half-hole", "centerline")}
    for key, allowed in conventions.items():
        if job[key] not in allowed:
            raise JobError(f"{key} 当前支持 {' / '.join(allowed)}")
    holes = whole(job["rim_holes"], 8, 256, "rim_holes")
    hub_holes = whole(job["hub_holes"], 8, 256, "hub_holes")
    if holes != hub_holes or holes % 4:
        raise JobError("rim_holes 与 hub_holes 必须相等且为 4 的倍数")
    erd, er = measure(job["erd_mm"], "erd_mm")
    fields(job["fit_mm"], ("max_short", "max_long"), "fit_mm")
    short, long = [number(job["fit_mm"][k], "fit_mm." + k) for k in ("max_short", "max_long")]
    sides = {}
    for side in SIDES:
        data = job[side]
        fields(data, ("pcd_mm", "center_mm", "bore_mm", "crosses", "series", "spares"), side)
        crosses = whole(data["crosses"], 0, holes // 8, side + ".crosses")
        spares = whole(data["spares"], 0, 999, side + ".spares")
        pcd, pr = measure(data["pcd_mm"], side + ".pcd_mm")
        distance, dr = measure(data["center_mm"], side + ".center_mm")
        bore, br = measure(data["bore_mm"], side + ".bore_mm")
        if er[0] <= pr[1] or br[1] >= pr[0]:
            raise JobError(f"{side}.pcd_mm 全区间须介于辐孔直径与 ERD 之间")
        if job["bore_correction"] == "centerline":
            bore, br = 0, (0, 0)
        nominal = length(erd, pcd, distance, holes, crosses, bore)
        low, high = interval(er, pr, dr, holes, crosses, br)
        if low <= 0:
            raise JobError(f"{side} 几何组合产生了非正的辐条长度")
        series = label(data["series"], side + ".series")
        items = sorted((row for row in stock.values() if row["series"] == series),
                       key=lambda row: row["length_mm"])
        if not items:
            raise JobError(f"{side}.series {series} 在目录中不存在")
        sides[side] = dict(series=series, installed=holes // 2, spares=spares, qty=holes // 2 + spares,
                           length_mm=nominal, range_mm=[low, high],
                           **choose_stock(items, low, high, nominal, short, long))
    payload = json.dumps([job, stock], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return {"schema": "spoke-plan/1", "digest": hashlib.sha256(payload.encode()).hexdigest(),
            "measurements": job, "sides": sides}


def make_ticket(report, by, choices):
    approved = label(by, "approved_by")
    decisions, issues = {}, []
    for side in SIDES:
        result = report["sides"][side]
        selected = choices.get(side)
        if selected is None:
            selected = result["suggested_sku"]
        if selected is None or selected not in result["eligible_skus"]:
            eligible = ", ".join(result["eligible_skus"]) or "无，须调整供货规格或重新测量"
            issues.append(f"{side} {selected or '待选择'}，全区间合格 SKU 为 {eligible}")
        decisions[side] = selected
    if issues:
        raise JobError(" / ".join(issues))
    return {"schema": "spoke-decision/1", "digest": report["digest"], "approved_by": approved,
            "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "choices": decisions}


def purchase(report, ticket, stock):
    fields(ticket, ("schema", "digest", "approved_by", "approved_at", "choices"), "确认单")
    if ticket["schema"] != "spoke-decision/1" or ticket["digest"] != report["digest"]:
        raise JobError("确认单与工单或目录的版本不同，请重新确认")
    fields(ticket["choices"], SIDES, "choices")
    for side in SIDES:
        label(ticket["choices"][side], "choices." + side)
    make_ticket(report, ticket["approved_by"], ticket["choices"])
    stamp = label(ticket["approved_at"], "approved_at")
    try:
        if datetime.fromisoformat(stamp).tzinfo is None:
            raise ValueError
    except ValueError as exc:
        raise JobError("approved_at 需要含时区的 ISO 日期时间") from exc
    lines = {}
    for side in SIDES:
        sku = ticket["choices"][side]
        count = report["sides"][side]
        line = lines.setdefault(sku, dict(stock[sku], left_qty=0, right_qty=0, qty=0, spares=0))
        line[side + "_qty"] = count["qty"]
        line["qty"] += count["qty"]
        line["spares"] += count["spares"]
    return {"schema": "spoke-order/1", "decision": ticket, "plan": report,
            "lines": [lines[k] for k in sorted(lines)]}


def compare(a, b):
    changes = {}
    for side in SIDES:
        old, new = a["sides"][side], b["sides"][side]
        keys = ("status", "nearest_skus", "eligible_skus", "suggested_sku", "qty", "range_mm", "series")
        changes[side] = {"delta_mm": new["length_mm"] - old["length_mm"],
                         "before": {k: old[k] for k in keys}, "after": {k: new[k] for k in keys}}
    return {"before_job": a["measurements"]["job"], "after_job": b["measurements"]["job"], "sides": changes}


def remeasurement(report, stock):
    """Compare one-at-a-time exact-center scenarios using the validated geometry."""
    from copy import deepcopy
    job = report["measurements"]
    results = {s: [] for s in SIDES}
    for side in SIDES:
        low, high = report["sides"][side]["range_mm"]
        for field in ("erd_mm", "pcd_mm", "center_mm", "bore_mm"):
            trial = deepcopy(job)
            holder = trial if field == "erd_mm" else trial[side]
            value = holder[field]
            if not isinstance(value, dict) or not value["plus_minus"]:
                continue
            holder[field] = value["value"]
            new = plan(trial, stock)["sides"][side]
            a, b = new["range_mm"]
            results[side].append(dict(field=field, range_mm=[a, b], shrink_mm=(high-low)-(b-a),
                                      nearest_skus=new["nearest_skus"], suggested_sku=new["suggested_sku"]))
        results[side].sort(key=lambda row: -row["shrink_mm"])
    return results
