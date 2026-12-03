"""Placement of the reading-order folios and the one-edge offset of each sheet."""
from dataclasses import dataclass
from math import isfinite

PT_PER_MM = 72 / 25.4


def number(value, label, minimum=0):
    if type(value) not in (float, int) or not isfinite(value) or value < minimum:
        raise ValueError(f"{label} 必须是至少 {minimum} 的有限数值")
    return float(value)


@dataclass(frozen=True)
class Offset:
    mm: float
    method: str
    observed: float | None = None
    first_anchor: int | None = None
    last_anchor: int | None = None


def measured_profile(sheets, observations):
    name = "edge_profile_mm"
    if not isinstance(observations, list) or len(observations) != sheets:
        raise ValueError(f"{name} 的长度必须等于该手的张数 {sheets}")
    if observations[0] is None or observations[-1] is None:
        raise ValueError(f"{name} 须提供首张零位和最内张的书口差")
    known = [(i, number(value, name)) for i, value in enumerate(observations)
             if value is not None]
    if known[0][1] != 0:
        raise ValueError(f"{name} 首张用作零位，须填 0")
    result = [Offset(0.0, "measured", 0.0, 1, 1)]
    for (left, low), (right, high) in zip(known, known[1:]):
        if low > high:
            raise ValueError(f"{name} 从第 {left+1} 到 {right+1} 张发生倒退，请复查层序和量测")
        for i in range(left+1, right):
            fraction = (i-left) / (right-left)
            result.append(Offset(low + (high-low)*fraction, "interpolated", None, left+1, right+1))
        result.append(Offset(high, "measured", high, right+1, right+1))
    return result


def calibrate(sheets, basis):
    if type(sheets) is not int or sheets < 1:
        raise ValueError("sheets 必须为正整数")
    modes = {"caliper_mm", "measured_edge_mm", "spread_pt", "edge_profile_mm"}
    if not isinstance(basis, dict) or len(basis) != 1 or not basis.keys() <= modes:
        raise ValueError("basis 只允许 caliper_mm、measured_edge_mm、spread_pt、edge_profile_mm 四选一")
    mode, raw = next(iter(basis.items()))
    if mode == "edge_profile_mm":
        return measured_profile(sheets, raw)
    value = number(raw, mode)
    if mode == "caliper_mm":
        return [Offset(depth*value, "caliper") for depth in range(sheets)]
    if sheets == 1 and value:
        raise ValueError("单张的内外页重合，请将实测值或跨页量设为 0")
    single = value / (2 * PT_PER_MM) if mode == "spread_pt" else value
    if mode == "measured_edge_mm":
        readings = [None]*sheets
        readings[0], readings[-1] = 0, single
        return measured_profile(sheets, readings)
    increment = single / max(sheets-1, 1)
    return [Offset(depth*increment, "spread") for depth in range(sheets)]


def layers(sheets, basis):
    return [layer.mm for layer in calibrate(sheets, basis)]


def faces(start, sheets):
    last = start + 4 * sheets - 1
    for depth in range(sheets):
        first, end = start + 2 * depth, last - 2 * depth
        yield (end, first), (first + 1, end - 1)
