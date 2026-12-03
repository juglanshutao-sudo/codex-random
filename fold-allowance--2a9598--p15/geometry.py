"""Saddle signatures. Positions are reading positions, starting at one."""
from math import isfinite

PT_PER_MM = 72 / 25.4


def number(value, label, minimum=0):
    if type(value) not in (float, int) or not isfinite(value) or value < minimum:
        raise ValueError(f"{label} 必须是至少 {minimum} 的有限数值")
    return float(value)


def layers(sheets, basis):
    if type(sheets) is not int or sheets < 1:
        raise ValueError("sheets 必须为正整数")
    modes = {"caliper_mm", "measured_edge_mm", "spread_pt"}
    if not isinstance(basis, dict) or len(basis) != 1 or not basis.keys() <= modes:
        raise ValueError("basis 只允许 caliper_mm、measured_edge_mm、spread_pt 三选一")
    mode, raw = next(iter(basis.items()))
    value = number(raw, mode)
    if mode == "caliper_mm":
        increment = value
    elif sheets == 1:
        if value:
            raise ValueError("单张的内外页重合，请将实测值或跨页量设为 0")
        increment = 0
    else:
        single = value / (2 * PT_PER_MM) if mode == "spread_pt" else value
        increment = single / (sheets - 1)
    return [depth * increment for depth in range(sheets)]


def faces(start, sheets):
    last = start + 4 * sheets - 1
    for depth in range(sheets):
        first, end = start + 2 * depth, last - 2 * depth
        yield (end, first), (first + 1, end - 1)
