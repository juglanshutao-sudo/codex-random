"""Piecewise-linear sensitometric analysis using base-10 decimals."""
import csv
import io
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext

D = Decimal


class InputError(ValueError):
    """A reading or analysis setting needs correction."""


def number(text, label, signed=True):
    try:
        n = D(text.strip())
    except (InvalidOperation, AttributeError, TypeError):
        raise InputError(f"{label} 需要十进制数") from None
    if not n.is_finite() or n.copy_abs() > 1000 or (not signed and n < 0):
        raise InputError(f"{label} 超出数值范围或非有限")
    if n != n.quantize(D("0.000000000001")):
        raise InputError(f"{label} 最多支持 12 位小数")
    return n.quantize(D("0.000000000001")) + 0


def fmt(n, places=12):
    """Use extra decimal places when different exposure solutions would coincide."""
    with localcontext() as ctx:
        ctx.prec = 60
        return format(n.quantize(D(1).scaleb(-places)).normalize() + 0, "f")


@dataclass(frozen=True)
class Point:
    step: str
    x: Decimal
    raw: Decimal
    y: Decimal
    wedge_density: Decimal | None = None


def keyed_rows(text, fields, name):
    reader = csv.DictReader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise InputError(f"{name} 表头应为 {','.join(fields)}")
    seen = set()
    for row in reader:
        label = f"{name} 第 {reader.line_num} 行"
        if None in row or None in row.values():
            raise InputError(f"{label}的列数不匹配")
        step = row["step"].strip()
        if not step or step in seen or any(ord(c) < 32 for c in step):
            raise InputError(f"{label}的阶梯名为空、重复或含控制字符")
        seen.add(step)
        yield label, step, row


def read_strip(csv_text, base, calibration=None):
    fields = ["step", "logH", "density"]
    wedge = {}
    if calibration is not None:
        fields = ["step", "density"]
        incident = number(calibration["incident_logH"], "无遮挡曝光 logH")
        for label, step, row in keyed_rows(calibration["csv"], ["step", "wedge_density"], "楔校准表"):
            wedge[step] = number(row["wedge_density"], f"{label} wedge_density", signed=False)
    series = []
    exposures = set()
    for line, step, row in keyed_rows(csv_text, fields, "试片表"):
        dw = None
        if calibration is None:
            x = number(row["logH"], f"{line} logH")
        else:
            if step not in wedge:
                raise InputError(f"{line}的阶梯 {step} 缺少对应校准读数")
            dw = wedge.pop(step)
            x = incident - dw
        raw = number(row["density"], f"{line} density", signed=False)
        if x in exposures:
            raise InputError(f"{line} logH 重复，请先核对重复测量")
        series.append(Point(step, x, raw, raw - base, dw))
        exposures.add(x)
    if wedge:
        raise InputError("楔校准表有未配对阶梯：" + "、".join(sorted(wedge)))
    if len(series) < 2:
        raise InputError("至少需要两个曝光阶梯")
    return sorted(series, key=lambda p: p.x)


def intersections(points, target):
    """Return connected components [left, right] of the inverse image."""
    spans = []
    for a, b in zip(points, points[1:]):
        if not min(a.y, b.y) <= target <= max(a.y, b.y):
            continue
        if a.y == b.y:
            left, right = a.x, b.x
        elif target == a.y:
            left = right = a.x
        elif target == b.y:
            left = right = b.x
        else:
            left = right = a.x + (target - a.y) * (b.x - a.x) / (b.y - a.y)
        if spans and spans[-1][1] == left:
            spans[-1] = (spans[-1][0], right)
        else:
            spans.append((left, right))
    return spans


def exposure_places(points, crossings):
    # Keep distinct measured positions and distinct inverse endpoints distinguishable.
    positions = {p.x for p in points}
    for spans in crossings.values():
        for left, right in spans:
            positions.update((left, right))
    places = 12
    while len({fmt(x, places) for x in positions}) != len(positions):
        places += 1
    return places


def inverse(target, spans, places):
    if not spans:
        status = "out_of_range"
    elif len(spans) > 1:
        status = "multiple"
    elif spans[0][0] != spans[0][1]:
        status = "plateau"
    else:
        status = "unique"
    return {"density": fmt(target), "status": status,
            "logH_ranges": [[fmt(l, places), fmt(r, places)] for l, r in spans]}


def gradient(points, lo, hi, crossings, places):
    left, right = crossings[lo], crossings[hi]
    record = {"low": inverse(lo, left, places), "high": inverse(hi, right, places)}
    if record["low"]["status"] != "unique" or record["high"]["status"] != "unique":
        return dict(record, status="unresolved_endpoints", value=None)
    x0, x1 = left[0][0], right[0][0]
    if x1 <= x0 or any(b.y < a.y and a.x < x1 and b.x > x0
                       for a, b in zip(points, points[1:])):
        return dict(record, status="reversing_interval", value=None)
    return dict(record, status="ok", value=fmt((hi - lo) / (x1 - x0)))


def analyze(csv_text, base_text, targets, limits, calibration=None, *, legacy=False):
    with localcontext() as ctx:
        ctx.prec = 60
        base = number(base_text, "底灰", signed=False)
        points = read_strip(csv_text, base, calibration)
        targets = [number(t, "目标净密度") for t in targets]
        low, high = (number(t, "梯度净密度") for t in limits)
        if low >= high:
            raise InputError("梯度的两个净密度端点须严格递增")
        crossings = {d: intersections(points, d) for d in dict.fromkeys([*targets, low, high])}
        places = 12 if legacy else exposure_places(points, crossings)
        diagnostics = []
        for p in points:
            if p.y < 0:
                diagnostics.append({"code": "below_base", "steps": [p.step]})
        for a, b in zip(points, points[1:]):
            if b.y <= a.y:
                diagnostics.append({"code": "reversal" if b.y < a.y else "plateau",
                                    "steps": [a.step, b.step]})
        curve = []
        for p in points:
            record = {"step": p.step, "logH": fmt(p.x), "raw": fmt(p.raw), "net": fmt(p.y)}
            if p.wedge_density is not None:
                record["wedge_density"] = fmt(p.wedge_density)
            curve.append(record)
        return {
            "base": fmt(base),
            "curve": curve,
            "targets": [inverse(t, crossings[t], places) for t in targets],
            "gradient": gradient(points, low, high, crossings, places),
            "diagnostics": diagnostics,
        }
