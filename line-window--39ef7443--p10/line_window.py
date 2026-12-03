#!/usr/bin/env python3
"""Convert named velocity slabs into channel weights on a shared frequency axis."""
import argparse
import json
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path

from fits_axis import load_axis, native_edges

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
    return rest, frame(axis), edges


def check_edges(edges):
    ascending = edges[1] > edges[0]
    if min(edges) <= 0 or any(a == b or (b > a) != ascending for a, b in zip(edges, edges[1:])):
        raise InputError("frequency edges must be positive and strictly monotonic")


def explicit_provenance(data, nchannels):
    meta = data.get("provenance")
    if meta is None:
        return None, None
    if not isinstance(meta, dict):
        raise InputError("provenance must be an object")
    if "native_edge_indices_descending" in meta or "native_edge_indices" in meta:
        keys = [k for k in ("native_edge_indices", "native_edge_indices_descending",
                             "native_fits_channels_1_based") if k in meta]
        count = meta.get("native_channels")
        if len(keys) != 1 or type(count) is not int or count < 1:
            raise InputError("native edge mapping needs one mapping and positive native_channels")
        ids = native_edges({"edge_indices": meta[keys[0]]}, count)
        if keys[0].endswith("descending") and ids[-1] >= ids[0]:
            raise InputError("declared descending native edge mapping is ascending")
    elif "native_fits_channels_1_based" in meta:
        limits = meta["native_fits_channels_1_based"]
        if not isinstance(limits, list) or len(limits) != 2 or any(type(i) is not int or i < 1 for i in limits):
            raise InputError("invalid native_fits_channels_1_based")
        if abs(limits[1]-limits[0])+1 != nchannels:
            raise InputError("native channel mapping does not match number of displayed channels")
        ids = native_edges({"channels": limits}, max(limits))
    else:
        return meta, None
    if len(ids) != nchannels+1:
        raise InputError("native channel mapping does not match number of displayed channels")
    return meta, ids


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


def analyze(data, base_dir=None, fits_override=None):
    with localcontext() as ctx:
        ctx.prec = 64
        if not isinstance(data, dict):
            raise InputError("input must be a JSON object")
        if "fits" in data:
            settings = data["fits"]
            if not isinstance(settings, dict) or any(k in data for k in ("axis", "rest_hz", "provenance")):
                raise InputError("fits supplies the axis, rest_hz and provenance")
            path = Path(fits_override) if fits_override else (Path(base_dir or ".") / required_text(settings, "file"))
            rest, raw_frame, edges, provenance, ids = load_axis(path, settings, C, UNITS)
            shared_frame = frame({"frame": raw_frame})
        else:
            if fits_override:
                raise InputError("--fits requires a fits configuration")
            rest, shared_frame, edges = read_axis(data)
            provenance, ids = explicit_provenance(data, len(edges)-1)
        check_edges(edges)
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
        if ids is not None:
            for row, a, b in zip(rows, ids, ids[1:]):
                row["native_channels_1_based"] = [min(a,b)+1, max(a,b)]
        result = dict(schema=1, line=required_text(data, "line"), rest_hz=rest,
                    frame=shared_frame, order="ascending" if edges[-1] > edges[0] else "descending",
                    measure="frequency", windows=summaries, channels=rows)
        if provenance is not None:
            result["provenance"] = provenance
        return result


def report(result):
    wins = result["windows"]
    lines = [f'{result["line"]} | {result["frame"]} | {result["order"]} | frequency fractions']
    for name, w in wins.items():
        lo, hi = w["hz"]
        lines.append(f'{name} ({w["convention"]})  {lo:,.3f} .. {hi:,.3f} Hz  '
                     f'| {w["in_band_fraction"]:.2%} of window in band')
    has_native = "native_channels_1_based" in result["channels"][0]
    lines.append("index  channel MHz (low .. high)          " + "  ".join(wins)
                 + ("  | native FITS (1-based)" if has_native else ""))
    for ch in result["channels"]:
        fractions = ch["fractions"].values()
        if any(fractions):
            lo, hi = ch["hz"]
            lines.append(f'{ch["index"]:>5}  {lo/10**6:>14.8f} .. {hi/10**6:<14.8f} '
                         + "  ".join(f"{v:.6f}" for v in fractions)
                         + ("  *" if ch["disputed"] else "")
                         + (f'  | {ch["native_channels_1_based"][0]}..{ch["native_channels_1_based"][1]}' if has_native else ""))
    lines.append("* different frequency fractions across windows; channel index starts at 0.")
    return "\n".join(lines)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def load_json(path):
    def reject_constant(value):
        raise InputError(f"invalid JSON numeric token {value}")

    return json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal,
                      object_pairs_hook=unique_object, parse_constant=reject_constant)


def render_json(value, depth=0):
    """Keep Decimal as a real JSON number, without rounding through binary64."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise InputError("nonfinite decimal in report")
        return str(value)
    if isinstance(value, dict):
        indent = "  " * (depth+1)
        entries = [json.dumps(k, ensure_ascii=False) + ": " + render_json(v, depth+1)
                   for k, v in value.items()]
        return ("{\n" + indent + (",\n"+indent).join(entries)
                + "\n" + "  "*depth + "}") if entries else "{}"
    if isinstance(value, list):
        return "[" + ", ".join(render_json(item, depth) for item in value) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--json", action="store_true", help="include every channel, even outside the window")
    parser.add_argument("--fits", type=Path, help="override the primary FITS or .hdr path in a fits configuration")
    args = parser.parse_args(argv)
    try:
        data = load_json(args.input)
        result = analyze(data, args.input.parent, args.fits)
        print(render_json(result) if args.json else report(result))
    except (OSError, ValueError, DecimalException) as exc:
        parser.exit(2, f"line-window: {exc}\n")


if __name__ == "__main__":
    main()
