#!/usr/bin/env python3
"""Convert named velocity slabs into channel weights on a shared frequency axis."""
import argparse
import json
import math
import sys
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path

C = Decimal("299792.458")  # km/s, exact
UNITS = {"Hz": 1, "kHz": 1000, "MHz": 10**6, "GHz": 10**9}
FRAMES = {"TOPOCENT", "GEOCENTR", "BARYCENT", "HELIOCEN", "LSRK", "LSRD",
          "GALACTOC", "LOCALGRP", "CMBDIPOL"}
CONVENTIONS = ("radio", "optical", "relativistic")


class InputError(ValueError):
    pass


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise InputError(f"{field} requires a JSON number")
    result = Decimal(str(value))
    if not result.is_finite():
        raise InputError(f"{field} must be finite")
    if result and (abs(result.adjusted()) > 100 or len(result.as_tuple().digits) > 28):
        raise InputError(f"{field} exceeds supported numeric precision or magnitude")
    return result


def required_text(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{key} requires non-empty text")
    return value.strip()


def frame(obj):
    value = required_text(obj, "frame").upper()
    if value not in FRAMES:
        raise InputError(f"unknown FITS spectral frame {value!r}")
    return value


def frequency(rest, v, convention):
    if convention == "radio" and v < C:
        return rest * (C-v) / C
    if convention == "optical" and v > -C:
        return rest * C / (C+v)
    if convention == "relativistic" and -C < v < C:
        return rest * ((C-v) / (C+v)).sqrt()
    raise InputError(f"invalid velocity {v} km/s for {convention}")


def read_axis(data):
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    rest = number(data.get("rest_hz"), "rest_hz")
    axis = data.get("axis")
    if rest <= 0 or not isinstance(axis, dict):
        raise InputError("supply positive rest_hz and an axis object")
    unit = required_text(axis, "unit")
    values = axis.get("edges")
    if unit not in UNITS or not isinstance(values, list) or len(values) < 2:
        raise InputError("axis requires Hz/kHz/MHz/GHz and at least two edges")
    edges = [number(value, "edge") * UNITS[unit] for value in values]
    ascending = edges[1] > edges[0]
    if min(edges) <= 0 or any(a == b or (b > a) != ascending for a, b in zip(edges, edges[1:])):
        raise InputError("frequency edges must be positive and strictly monotonic")
    return rest, frame(axis), edges


def read_windows(data, rest, axis_frame):
    items = data.get("windows")
    if not isinstance(items, list) or not items:
        raise InputError("supply at least one window")
    results = {}
    for item in items:
        if not isinstance(item, dict):
            raise InputError("each window must be an object")
        name = required_text(item, "name")
        if name in results:
            raise InputError(f"duplicate window name {name!r}")
        window_frame = frame(item)
        if window_frame != axis_frame:
            raise InputError(f"{name}: frame mismatch {window_frame} vs {axis_frame}")
        convention = required_text(item, "convention")
        limits = item.get("km_s")
        if convention not in CONVENTIONS or not isinstance(limits, list) or len(limits) != 2:
            raise InputError(f"{name}: supply a supported convention and two km_s limits")
        a, b = [number(v, "km_s") for v in limits]
        if a >= b:
            raise InputError(f"{name}: km_s must run from smaller to larger velocity")
        lo, hi = (frequency(rest, v, convention) for v in (b, a))
        if lo >= hi:
            raise InputError(f"{name}: frequency interval below working precision")
        results[name] = (convention, [a, b], lo, hi)
    return results


def analyze(data):
    with localcontext() as ctx:
        ctx.prec = 64
        rest, shared_frame, edges = read_axis(data)
        wins = read_windows(data, rest, shared_frame)
        rows = []
        band = [min(edges[0], edges[-1]), max(edges[0], edges[-1])]
        summaries = {}
        for name, (conv, velocity, lo, hi) in wins.items():
            coverage = max(Decimal(0), min(band[1], hi) - max(band[0], lo))
            summaries[name] = dict(convention=conv, km_s=velocity, hz=[lo, hi],
                                   in_band_hz=coverage, in_band_fraction=coverage / (hi-lo))
        for index, (a, b) in enumerate(zip(edges, edges[1:])):
            low, high = sorted([a, b])
            weights = {}
            for name, (_, _, lo, hi) in wins.items():
                overlap = max(Decimal(0), min(high, hi)-max(low, lo))
                weights[name] = overlap / (high-low)
            rows.append(dict(index=index, hz=[low, high], fractions=weights,
                             disputed=len(set(weights.values())) > 1))
        return dict(schema=1, line=required_text(data, "line"), rest_hz=rest,
                    frame=shared_frame, order="ascending" if edges[-1] > edges[0] else "descending",
                    measure="frequency", windows=summaries, channels=rows)


def report(result):
    wins = result["windows"]
    lines = [f'{result["line"]} | {result["frame"]} | {result["order"]} | frequency fractions']
    for name, w in wins.items():
        lo, hi = w["hz"]
        lines.append(f'{name} ({w["convention"]})  {lo:,.3f} .. {hi:,.3f} Hz  '
                     f'| {w["in_band_fraction"]:.2%} of window in band')
    lines.append("index  channel MHz (low .. high)          " + "  ".join(wins))
    for ch in result["channels"]:
        fractions = ch["fractions"].values()
        if any(fractions):
            lo, hi = ch["hz"]
            lines.append(f'{ch["index"]:>5}  {lo/10**6:>14.8f} .. {hi/10**6:<14.8f} '
                         + "  ".join(f"{v:.6f}" for v in fractions)
                         + ("  *" if ch["disputed"] else ""))
    lines.append("* different frequency fractions across windows; channel index starts at 0.")
    return "\n".join(lines)


def json_number(x):
    value = float(x)
    if not math.isfinite(value):
        raise InputError("number outside JSON export range")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--json", action="store_true", help="include every channel, even outside the window")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), parse_float=Decimal)
        result = analyze(data)
        print(json.dumps(result, default=json_number, indent=2, ensure_ascii=False,
                         allow_nan=False) if args.json else report(result))
    except (OSError, ValueError, DecimalException) as exc:
        parser.exit(2, f"line-window: {exc}\n")


if __name__ == "__main__":
    main()
