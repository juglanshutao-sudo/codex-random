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


def fmt(n):
    """Human-readable decimal with twelve fractional places at most."""
    with localcontext() as ctx:
        ctx.prec = 60
        return format(n.quantize(D("0.000000000001")).normalize() + 0, "f")


@dataclass(frozen=True)
class Point:
    step: str
    x: Decimal
    raw: Decimal
    y: Decimal


def read_strip(csv_text, base):
    rows = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff"), newline=""), strict=True)
    fields = ["step", "logH", "density"]
    if sorted(rows.fieldnames or []) != sorted(fields):
        raise InputError("CSV 表头应为 step,logH,density")
    series = []
    labels = set()
    exposures = set()
    for row in rows:
        line = rows.line_num
        if None in row or None in row.values():
            raise InputError(f"第 {line} 行的列数不匹配")
        step = row["step"].strip()
        if not step or step in labels or any(ord(c) < 32 for c in step):
            raise InputError(f"第 {line} 行的阶梯名为空、重复或含控制字符")
        x = number(row["logH"], f"第 {line} 行 logH")
        raw = number(row["density"], f"第 {line} 行 density", signed=False)
        if x in exposures:
            raise InputError(f"第 {line} 行 logH 重复，请先核对重复测量")
        series.append(Point(step, x, raw, raw - base))
        labels.add(step)
        exposures.add(x)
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


def inverse(points, target):
    spans = intersections(points, target)
    if not spans:
        status = "out_of_range"
    elif len(spans) > 1:
        status = "multiple"
    elif spans[0][0] != spans[0][1]:
        status = "plateau"
    else:
        status = "unique"
    return {"density": fmt(target), "status": status,
            "logH_ranges": [[fmt(l), fmt(r)] for l, r in spans]}


def gradient(points, lo, hi):
    if lo >= hi:
        raise InputError("梯度的两个净密度端点须严格递增")
    left, right = intersections(points, lo), intersections(points, hi)
    record = {"low": inverse(points, lo), "high": inverse(points, hi)}
    if record["low"]["status"] != "unique" or record["high"]["status"] != "unique":
        return dict(record, status="unresolved_endpoints", value=None)
    x0, x1 = left[0][0], right[0][0]
    if x1 <= x0 or any(b.y < a.y and a.x < x1 and b.x > x0
                       for a, b in zip(points, points[1:])):
        return dict(record, status="reversing_interval", value=None)
    return dict(record, status="ok", value=fmt((hi - lo) / (x1 - x0)))


def analyze(csv_text, base_text, targets, limits):
    with localcontext() as ctx:
        ctx.prec = 60
        base = number(base_text, "底灰", signed=False)
        points = read_strip(csv_text, base)
        diagnostics = []
        for p in points:
            if p.y < 0:
                diagnostics.append({"code": "below_base", "steps": [p.step]})
        for a, b in zip(points, points[1:]):
            if b.y <= a.y:
                diagnostics.append({"code": "reversal" if b.y < a.y else "plateau",
                                    "steps": [a.step, b.step]})
        return {
            "base": fmt(base),
            "curve": [{"step": p.step, "logH": fmt(p.x), "raw": fmt(p.raw),
                       "net": fmt(p.y)} for p in points],
            "targets": [inverse(points, number(t, "目标净密度")) for t in targets],
            "gradient": gradient(points, *(number(t, "梯度净密度") for t in limits)),
            "diagnostics": diagnostics,
        }
