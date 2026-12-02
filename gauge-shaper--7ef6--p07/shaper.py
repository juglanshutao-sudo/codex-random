"""Plan one flat sleeve panel. Python 3.10+, standard library only."""
import argparse
import json
import sys
from fractions import Fraction
from math import floor, ceil, lcm
from pathlib import Path

REQUIRED = "unit swatch_stitches swatch_rows swatch_width swatch_height start_width end_width height tolerance repeat border edge amount legal first_plain last_plain".split()


def plan(spec):
    if not isinstance(spec, dict) or set(spec) != set(REQUIRED):
        raise ValueError("expected exactly these fields: " + ", ".join(REQUIRED))

    def number(key, minimum=0, integer=False):
        v = spec[key]
        if type(v) not in (int, float, str):
            raise ValueError(key + " requires a number")
        try:
            n = Fraction(str(v))
        except (ValueError, ZeroDivisionError):
            raise ValueError(key + " requires a finite number") from None
        if n < minimum or n > 100000 or (integer and n.denominator != 1):
            raise ValueError("invalid value for " + key)
        return int(n) if integer else n

    def choice(key, options):
        if spec[key] not in options:
            raise ValueError(key + " must be one of " + ", ".join(options))
        return spec[key]

    unit = choice("unit", ("cm", "in"))
    edge = choice("edge", ("left", "right", "both"))
    legal = choice("legal", ("odd", "even", "all"))
    dims = [number(k) for k in ("swatch_width", "swatch_height", "start_width", "end_width", "height")]
    if min(dims) <= 0:
        raise ValueError("swatch and panel dimensions must be positive")
    w, h, start, end, height = dims
    sg = number("swatch_stitches", 1, True) / w
    rg = number("swatch_rows", 1, True) / h
    tol = number("tolerance")
    repeat = number("repeat", 1, True)
    border = number("border", 0, True)
    amount = number("amount", 1, True)
    step = amount * (2 if edge == "both" else 1)
    stride = lcm(step, repeat)
    rows = floor(height * rg + Fraction(1, 2))
    if not 1 <= rows <= 100000:
        raise ValueError("rounded section must have 1..100000 rows")
    first, last = [number(k, 0, True) for k in ("first_plain", "last_plain")]
    if max(first, last) > rows:
        raise ValueError("each reserved plain-row count must fit the section")
    slots = [r for r in range(first + 1, rows - last + 1)
             if legal == "all" or r % 2 == (legal == "odd")]

    def bounds(target):
        # Positive complete motifs between total border stitches.
        lo = max(1, ceil(((target - tol) * sg - border) / repeat))
        hi = floor(((target + tol) * sg - border) / repeat)
        return border + lo * repeat, border + hi * repeat

    a, b = bounds(start)
    c, d = bounds(end)
    if (b - a) // repeat > 100000:
        raise ValueError("reduce tolerance: more than 100001 possible cast-ons")
    best = None
    min_events = None
    for s in range(a, b+1, repeat):
        low = max(c, s) if end >= start else c
        high = min(d, s) if end <= start else d
        lo, hi = ceil(Fraction(low-s, stride)), (high-s)//stride
        if lo > hi:
            continue
        nearest = min(hi, max(lo, 0))
        needed = abs(nearest) * stride // step
        min_events = needed if min_events is None else min(min_events, needed)
        cap = len(slots)*step//stride
        lo, hi = max(lo, -cap), min(hi, cap)
        if lo > hi:
            continue
        ideal = (end * sg - s) / stride
        for k in (floor(ideal), ceil(ideal)):
            e = s + stride * max(lo, min(hi, k))
            se, ee = abs(s/sg-start), abs(e/sg-end)
            rank = (se+ee, max(se,ee), se, s, e)
            if best is None or rank < best:
                best = rank
    if best is None:
        if a>b or c>d:
            why = "No endpoint motif count inside width tolerance at " + ", ".join(
                label for label, missing in (("cast-on", a>b), ("finish", c>d)) if missing)
        elif min_events is None:
            why = f"No direction-compatible endpoint pair differs by a multiple of {stride} stitches"
        else:
            why = f"At least {min_events} shaping rows required; only {len(slots)} eligible"
        repair = {}
        if min_events is not None:
            spacing = 1 if legal == "all" else 2
            first_slot = first + 1
            if legal != "all" and first_slot % 2 != (legal == "odd"):
                first_slot += 1
            required_rows = first_slot + (min_events - 1) * spacing + last
            new_height = required_rows / rg
            repair = dict(extra_eligible_rows=min_events-len(slots), extra_section_rows=required_rows-rows,
                          suggested_rows=required_rows, suggested_height=str(new_height), unit=unit,
                          within_input_limits=required_rows <= 100000 and new_height <= 100000)
        return dict(repair=repair, status="infeasible", reason=why, endpoint_bounds=[[a,b],[c,d]], repeat=repeat,
                    endpoint_bounds_unit="total stitches including borders", border=border,
                    event_step=step, eligible=len(slots), rows=rows)
    s, e = best[-2:]
    events = abs(e-s)//step
    active = {slots[(2*i+1)*len(slots)//(2*events)] for i in range(events)}
    delta = step if e>s else -step
    count = s
    sheet = []
    peak = abs(s/sg - start)
    peak_row = 0
    for row in range(1, rows+1):
        op = "work in pattern"
        if row in active:
            count += delta
            op = ("increase" if delta>0 else "decrease") + f" {amount} at " + (
                "each edge" if edge=="both" else edge+" edge")
        ideal_width = start + (end-start) * Fraction(row, rows)
        deviation = abs(count/sg - ideal_width)
        if deviation > peak:
            peak, peak_row = deviation, row
        sheet.append(dict(row=row, face="RS" if row%2 else "WS", action=op, stitches=count))
    assert count == e
    return dict(max_contour_error=str(peak), max_error_row=peak_row, status="ready", unit=unit, cast_on=s, finish=e, actual_start=str(s/sg),
                actual_end=str(e/sg), actual_height=str(rows/rg), start_error=str(s/sg-start),
                end_error=str(e/sg-end), events=events, eligible=len(slots), worksheet=sheet)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec", type=Path, help="JSON panel measurements (see examples/sleeve.json)")
    p.add_argument("--json", action="store_true", help="emit machine-readable result and exact fractions")
    args = p.parse_args()
    try:
        result = plan(json.loads(args.spec.read_text(), parse_float=str))
    except (OSError, ValueError) as exc:
        p.exit(2, f"Input error: {exc}\n")
    if args.json:
        print(json.dumps(result, indent=2))
    elif result["status"] == "infeasible":
        print("Infeasible:", result["reason"])
        print("Cast-on and finish bounds:", result["endpoint_bounds"], result["endpoint_bounds_unit"])
        print(f"Border {result['border']}, repeat {result['repeat']}, change per event {result['event_step']} stitches.")
        print(f"{result['eligible']} eligible of {result['rows']} rows.")
        if r := result["repair"]:
            print(f"Need {r['extra_eligible_rows']} extra eligible rows. Extend by {r['extra_section_rows']} rows to {r['suggested_height']} {r['unit']}.")
            if not r["within_input_limits"]:
                print("Required extension exceeds supported input range.")
    else:
        print(f"Cast on {result['cast_on']} stitches. Finish with {result['finish']}.")
        print("Blocked panel (width → width × height):",
              *(f"{float(Fraction(result[k])):.3f}" for k in ("actual_start","actual_end","actual_height")),result["unit"])
        print("Signed width errors:",result["start_error"],result["end_error"],result["unit"])
        print(f"Maximum width error from requested taper: {result['max_contour_error']} {result['unit']} at row {result['max_error_row']}.")
        for r in result["worksheet"]:
            print(f"[ ] {r['row']:4} {r['face']}  {r['action']:<29} {r['stitches']:4} sts")
    return int(result["status"] == "infeasible")


if __name__ == "__main__":
    sys.exit(main())
