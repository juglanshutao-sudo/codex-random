"""External spur gear span planning and inspection, using millimetres."""
import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def interval(value, name, nonnegative=False):
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} must contain two bounds")
    lo, hi = [number(x, name) for x in value]
    if lo > hi or (nonnegative and lo < 0):
        raise ValueError(f"invalid bounds for {name}")
    return lo, hi


def label(value, name):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{name} requires printable text")
    return value.strip()


def encloses(lo, v, hi):
    # Permit a few floating-point roundoff units on a closed boundary.
    margin = 8 * math.ulp(max(abs(lo), abs(hi), abs(v), 1))
    return lo - margin <= v <= hi + margin


class Gear:
    def __init__(self, d):
        if not isinstance(d, dict):
            raise ValueError("drawing must be a JSON object")
        if d.get("type") != "external_spur":
            raise ValueError("type must be external_spur")
        self.order = label(d.get("order"), "order")
        self.instrument = label(d.get("instrument"), "instrument")
        self.source = d.get("data_source")
        if self.source not in ("simulated", "measured"):
            raise ValueError("data_source must be simulated or measured")
        self.z = d.get("teeth")
        if type(self.z) is not int or self.z < 2:
            raise ValueError("teeth must be an integer >= 2")
        self.m = number(d.get("module_mm"), "module_mm")
        self.deg = number(d.get("pressure_angle_deg"), "pressure_angle_deg")
        self.x = number(d.get("profile_shift"), "profile_shift")
        self.thinning = number(d.get("nominal_thinning_mm", 0), "nominal_thinning_mm")
        if self.m <= 0 or not 0 < self.deg < 90 or self.thinning < 0:
            raise ValueError("require m > 0, 0 < pressure_angle_deg < 90 and thinning >= 0")
        self.a = math.radians(self.deg)
        self.co = math.cos(self.a)
        self.r = self.m * self.z / 2
        self.rb = self.r * self.co
        self.pitch = math.pi * self.m * self.co
        self.gain = 2 * self.m * math.sin(self.a)
        self.standard_one = self.m * self.co * (math.pi / 2 + self.z * (math.tan(self.a) - self.a))
        self.offset = self.gain * self.x - self.thinning * self.co
        s = self.m * math.pi / 2 + self.offset / self.co
        if not (0 < s < math.pi * self.m and 0 < self.rb < math.inf and self.gain > 0
                and 0 < self.width(self.z) < math.inf):
            raise ValueError("drawing must have positive material and space at reference circle")
        self.active = interval(d.get("active_radii_mm"), "active_radii_mm", True)
        self.gauge = interval(d.get("instrument_range_mm"), "instrument_range_mm", True)
        self.limits = interval(d.get("deviation_limits_mm"), "deviation_limits_mm")
        self.prior = interval(d.get("inverse_thinning_mm"), "inverse_thinning_mm", True)
        if self.active:
            low, high = self.active
            if low < self.rb or low >= high:
                raise ValueError("active radii must be increasing and start at or above base radius")
            top = math.acos(self.rb / high)
            half_angle = s / (2 * self.r) + (math.tan(self.a) - self.a) - (math.tan(top) - top)
            if half_angle <= 0:
                raise ValueError("active flank extends above the theoretical pointed tooth")

    def width(self, k):
        return self.standard_one + self.offset + (k - 1) * self.pitch

    def radius(self, w):
        return math.hypot(self.rb, w / 2)

    def contact(self, w):
        if w <= 0:
            return "nonpositive-span"
        if self.gauge and not encloses(self.gauge[0], w, self.gauge[1]):
            return "outside-instrument-range"
        if self.active and not encloses(self.active[0], self.radius(w), self.active[1]):
            return "outside-active-flank"
        if self.active is None:
            return "active-flank-unknown"
        return "inside-active-flank"

    def base_info(self):
        return {"order": self.order, "data_source": self.source, "instrument": self.instrument,
                "teeth": self.z, "module_mm": self.m, "pressure_angle_deg": self.deg,
                "profile_shift": self.x, "nominal_thinning_mm": self.thinning,
                "base_radius_mm": self.rb, "base_pitch_mm": self.pitch,
                "active_radii_mm": self.active, "instrument_range_mm": self.gauge,
                "deviation_limits_mm": self.limits, "inverse_thinning_mm": self.prior}


def first_true_k(last, condition):
    lo, hi = 1, last + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if condition(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def side(value, limits):
    if limits is None or encloses(limits[0], value, limits[1]):
        return 0
    return -1 if value < limits[0] else 1


def plan(g):
    # Search monotone contact radii with exactly the same rounded bounds used at inspection.
    target_w = 2 * g.r * math.sin(g.a)
    k_float = 1 + (target_w - g.width(1)) / g.pitch
    theoretical = min(g.z, max(1, math.floor(k_float + .5)))
    valid = None
    selected = None
    if g.active:
        def sides(k):
            w = g.width(k)
            return side(g.radius(w), g.active), side(w, g.gauge)

        lo = first_true_k(g.z, lambda k: min(sides(k)) >= 0)
        hi = first_true_k(g.z, lambda k: max(sides(k)) > 0) - 1
        if lo <= hi:
            valid = [lo, hi]
            selected = min(hi, max(lo, theoretical))
    near = selected or theoretical
    show = sorted({theoretical, near, max(1, near - 1), min(g.z, near + 1)})
    return {**g.base_info(), "theoretical_k": theoretical, "recommended_k": selected,
            "usable_k_range": valid,
            "candidates": [{"k": k, "nominal_mm": g.width(k), "contact_radius_mm": g.radius(g.width(k)),
                            "contact": g.contact(g.width(k))} for k in show]}


def inverse(g, used):
    if not used:
        return {"status": "no-usable-readings", "x_interval": None}
    offsets = [r["residual_mm"] + g.offset for r in used]
    mean = statistics.mean(offsets)
    lower = [(d - r["bound_mm"], r["index"]) for d, r in zip(offsets, used)]
    upper = [(d + r["bound_mm"], r["index"]) for d, r in zip(offsets, used)]
    lo, lower_row = max(lower, key=lambda bound: bound[0])
    hi, upper_row = min(upper, key=lambda bound: bound[0])
    result = {"x_interval": None, "n": len(used), "offset_mean_mm": mean,
              "x_at_zero_thinning": mean / g.gain, "common_offset_mm": None,
              "lower_bound_row": lower_row, "upper_bound_row": upper_row,
              "x_per_mm_thinning": g.co / g.gain}
    if lo > hi:
        if lo - hi > 8 * math.ulp(max(1, max(r["span_mm"] for r in used))):
            return {**result, "status": "inconsistent", "interval_gap_mm": lo - hi}
        lo = hi = (lo + hi) / 2
    result["common_offset_mm"] = [lo, hi]
    if g.prior is None:
        return {**result, "status": "unidentified-thinning"}
    xmin = (lo + g.prior[0] * g.co) / g.gain
    xmax = (hi + g.prior[1] * g.co) / g.gain
    return {**result, "status": "conditional", "x_interval": [xmin, xmax]}


def same_position_pitch(g, used):
    positions = {}
    for row in used:
        sets = positions.setdefault(row["position"], {})
        sets.setdefault(row["k"], []).append(row)
    checks = []
    for pos, sets in positions.items():
        spans = {}
        for k, repeats in sets.items():
            low = max(r["span_mm"] - r["bound_mm"] for r in repeats)
            high = min(r["span_mm"] + r["bound_mm"] for r in repeats)
            if low > high and encloses(high, low, high):
                low = high = (low + high) / 2
            spans[k] = (low, high)
        counts = sorted(sets)
        for a, b in zip(counts, counts[1:]):
            alo, ahi = spans[a]
            blo, bhi = spans[b]
            bounds = None
            status = "inconsistent-repeats"
            if alo <= ahi and blo <= bhi:
                bounds = [(blo - ahi) / (b - a), (bhi - alo) / (b - a)]
                # Compare widths at their original scale before taking a difference.
                w_delta = (b - a) * g.pitch
                eps = 8 * math.ulp(max(1, abs(bhi), abs(ahi)))
                ok = blo - ahi - eps <= w_delta <= bhi - alo + eps
                status = "compatible" if ok else "base-pitch-mismatch"
            checks.append({"position": pos, "low_k": a, "high_k": b, "interval_mm": bounds,
                           "low_rows": [r["index"] for r in sets[a]],
                           "high_rows": [r["index"] for r in sets[b]], "status": status})
    return checks


def inspect(g, readings):
    rows = []
    used = []
    for i, record in enumerate(readings, start=1):
        pos = label(record.get("position"), f"reading {i} position")
        k = record.get("k")
        if type(k) is not int or not 1 <= k <= g.z:
            raise ValueError(f"reading {i}: k must be an integer from 1 to {g.z}")
        w = number(record.get("span_mm"), f"reading {i} span_mm")
        u = number(record.get("bound_mm"), f"reading {i} bound_mm")
        if not 0 <= u < w or not math.isfinite(w + u):
            raise ValueError(f"reading {i}: require 0 <= bound_mm < span_mm and finite endpoints")
        nominal = g.width(k)
        e = w - nominal
        # Require the planned and full observed contact intervals to be available.
        checks = [g.contact(v) for v in [nominal, w - u, w + u]]
        contact = next((v for v in checks if v != "inside-active-flank"), "inside-active-flank")
        decision = "hold-contact"
        if contact == "inside-active-flank":
            decision = "no-limits"
            if g.limits:
                low, high = g.limits
                inside = lambda v: encloses(nominal + low, v, nominal + high)
                if inside(w - u) and inside(w + u):
                    decision = "within-limits"
                elif (w + u < nominal + low and not inside(w + u)) or (w - u > nominal + high and not inside(w - u)):
                    decision = "outside-limits"
                else:
                    decision = "straddles-limit"
        row = {"index": i, "position": pos, "k": k, "span_mm": w, "bound_mm": u,
               "nominal_mm": nominal, "residual_mm": e, "contact_radius_mm": g.radius(w),
               "contact": contact, "decision": decision}
        rows.append(row)
        if contact == "inside-active-flank":
            used.append(row)
    if not rows:
        raise ValueError("at least one reading is required")
    residuals = [r["residual_mm"] for r in used]
    return {**plan(g), "rows": rows, "used_count": len(used),
            "residual_mean_mm": statistics.mean(residuals) if used else None,
            "residual_range_mm": max(residuals) - min(residuals) if used else None,
            "pitch_checks": same_position_pitch(g, used), "inverse": inverse(g, used)}


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = ["position", "k", "span_mm", "bound_mm"]
        if sorted(reader.fieldnames or []) != sorted(columns):
            raise ValueError(f"CSV header must contain {', '.join(columns)}")
        rows = []
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("wrong field count")
                rows.append({**row, "k": int(row["k"]), "span_mm": float(row["span_mm"]),
                             "bound_mm": float(row["bound_mm"])})
            except ValueError as e:
                raise ValueError(f"CSV line {reader.line_num}: {e}") from e
        return rows


def render(r):
    def fmt(v):
        return "—" if v is None else f"{v:.6f}"

    def bounds(v):
        return "unspecified" if v is None else " … ".join(fmt(x) for x in v)

    print(f"SPAN MICROMETER   |   {r['order']}   |   {r['data_source'].upper()}")
    print(f"Instrument: {r['instrument']}   range (mm): {bounds(r['instrument_range_mm'])}")
    print(f"Drawing: z={r['teeth']}  m={r['module_mm']} mm  α={r['pressure_angle_deg']}°"
          f"  x={r['profile_shift']}  reference thinning={r['nominal_thinning_mm']} mm")
    print(f"Base radius {fmt(r['base_radius_mm'])} mm  |  base pitch {fmt(r['base_pitch_mm'])} mm")
    print(f"Unmodified active radius (mm): {bounds(r['active_radii_mm'])}")
    print("Recommended k:", r["recommended_k"] or "HOLD", "| reference-circle target k:", r["theoretical_k"],
          "| available integer interval:", r["usable_k_range"] or "unverified/empty")
    print("  k     nominal mm    contact r mm   nominal contact")
    for c in r["candidates"]:
        print(f"{c['k']:3d}  {c['nominal_mm']:13.6f}  {c['contact_radius_mm']:13.6f}   {c['contact']}")
    print("Use parallel faces on unmodified flanks. Verify access, alignment and gauge setup at the bench.")
    if "rows" not in r:
        return
    print(f"\nSPAN READINGS   |   drawing residual limits (mm): {bounds(r['deviation_limits_mm'])}")
    print("position           k     W mm       ± mm      nominal     Δ mm       contact / decision")
    for row in r["rows"]:
        print(f"{row['position']:<15} {row['k']:4d} {row['span_mm']:10.5f} {row['bound_mm']:9.5f}"
              f" {row['nominal_mm']:11.5f} {row['residual_mm']:+10.5f}   {row['contact']} / {row['decision']}")
    print(f"Usable: {r['used_count']}/{len(r['rows'])} | mean residual {fmt(r['residual_mean_mm'])} mm"
          f" | peak-to-peak residual {fmt(r['residual_range_mm'])} mm")
    if r["pitch_checks"]:
        print("\nSAME-POSITION SPAN DIFFERENCES   |   expected base pitch (mm):", fmt(r["base_pitch_mm"]))
        for check in r["pitch_checks"]:
            print(f"{check['position']}  k={check['low_k']}→{check['high_k']}  "
                  f"pitch (mm): {bounds(check['interval_mm'])}  {check['status']}"
                  f"  [rows {check['low_rows']} / {check['high_rows']}]")
    a = r["inverse"]
    print("\nCOMMON OFFSET / INVERSE   |  " + a["status"])
    if "offset_mean_mm" in a:
        print(f"Compatible offset (mm): {bounds(a['common_offset_mm'])}")
        print(f"Mean-fit family: x = {fmt(a['x_at_zero_thinning'])} + {fmt(a['x_per_mm_thinning'])} × thinning_mm")
        if "interval_gap_mm" in a:
            print(f"Shared interval misses by {fmt(a['interval_gap_mm'])} mm.")
            print(f"Lower edge from reading {a['lower_bound_row']}; upper edge from reading {a['upper_bound_row']}.")
        if a["x_interval"] is not None:
            print(f"External thinning assumption (mm): {bounds(r['inverse_thinning_mm'])}"
                  f"  |  conditional x: {bounds(a['x_interval'])}")
        print("Local wear, reference tooth thinning and rack shift can share a span signature.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ["plan", "inspect"]:
        cmd = sub.add_parser(name)
        cmd.add_argument("drawing", type=Path)
        if name == "inspect":
            cmd.add_argument("readings", type=Path)
        cmd.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        gear = Gear(json.loads(args.drawing.read_text(encoding="utf-8")))
        result = plan(gear) if args.command == "plan" else inspect(gear, load_csv(args.readings))
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            render(result)
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        p.exit(2, f"span-micrometer: {exc}\n")


if __name__ == "__main__":
    main()
