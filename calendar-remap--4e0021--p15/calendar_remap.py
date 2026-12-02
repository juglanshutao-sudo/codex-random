"""Conservative bounded CF-style time-series remapping for NetCDF3."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile

import numpy as np
from scipy.io import netcdf_file

from cell_trace import explain
from calendar_axis import axis_units, canonical, first, regular, year_of
from transfer import remap

FILL = -9.969209968386869e36
RESERVED = {"time", "time_bounds", "coverage", "known_component", "contributor_count"}
UNITS = {"sum": {"mm", "kg m-2", "m", "1"},
         "mean": {"K", "degC", "degree_Celsius", "mm day-1", "kg m-2 s-1", "1"}}
DEFAULT_FILL = {"b": -127, "h": -32767, "i": -2147483647,
                "f": 9.969209968386869e36, "d": 9.969209968386869e36}


def attr(var, key):
    val = getattr(var, key, None)
    if not isinstance(val, bytes):
        raise ValueError(f"missing or invalid text attribute {key}")
    return val.decode("ascii")


def numbers(var, label, allow_missing=False):
    if any(hasattr(var, k) for k in ("scale_factor", "add_offset", "_Unsigned")):
        raise ValueError(f"{label}: packed/unsigned variables require prior decoding")
    if var.typecode() not in DEFAULT_FILL:
        raise ValueError(f"{label}: expected a numeric NetCDF3 variable")
    data = var[:].copy()
    mask = np.isnan(data)
    fill = getattr(var, "_FillValue", DEFAULT_FILL[var.typecode()])
    for key in (fill, getattr(var, "missing_value", [])):
        for v in np.atleast_1d(key):
            mask |= data == v
    if hasattr(var, "valid_range"):
        limits = np.asarray(var.valid_range)
        if limits.shape != (2,) or limits[0] > limits[1]:
            raise ValueError(f"{label}: invalid valid_range")
        mask |= (data < limits[0]) | (data > limits[1])
    if hasattr(var, "valid_min"):
        mask |= data < var.valid_min
    if hasattr(var, "valid_max"):
        mask |= data > var.valid_max
    if (mask.any() and not allow_missing) or np.any(np.isinf(data)):
        raise ValueError(f"{label}: missing or non-finite coordinate/value")
    return [None if m else F(str(v)) for v, m in zip(data.flat, mask.flat)]


def variable(nc, name):
    if name not in nc.variables:
        raise ValueError(f"NetCDF variable {name!r} is missing")
    return nc.variables[name]


def read_axis(nc):
    t = variable(nc, "time")
    cal = canonical(attr(t, "calendar"))
    units = attr(t, "units")
    origin, divisor = axis_units(units, cal)
    b = variable(nc, attr(t, "bounds"))
    if t.dimensions != ("time",) or len(b.shape) != 2 or b.dimensions[0] != "time" or b.shape != (t.shape[0], 2) or not t.shape[0]:
        raise ValueError("expected time(time) and nonempty time bounds shaped (time,2)")
    if hasattr(b, "calendar") and canonical(attr(b, "calendar")) != cal:
        raise ValueError("time bounds calendar disagrees with coordinate")
    if hasattr(b, "units") and axis_units(attr(b, "units"), cal) != (origin, divisor):
        raise ValueError("time bounds units disagree with coordinate")
    centers = numbers(t, "time")
    edges = numbers(b, "time bounds")
    result = []
    prev_center = None
    for i, center in enumerate(centers):
        left, right = edges[i*2:i*2+2]
        if left >= right or not left <= center <= right:
            raise ValueError(f"time cell {i}: ordered bounds must contain coordinate")
        if prev_center is not None and center <= prev_center:
            raise ValueError(f"time cell {i}: coordinate must increase")
        prev_center = center
        a, z = origin + left/divisor, origin + right/divisor
        year_of(cal, a)
        year_of(cal, z)
        if result and a < result[-1][1]:
            raise ValueError(f"time cell {i}: overlapping or unsorted bounds")
        result.append((a, z))
    return cal, result


def read_source(path, name):
    if name in RESERVED or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise ValueError("choose a supported, non-reserved series variable name")
    with netcdf_file(path, "r", mmap=False) as nc:
        cal, bounds = read_axis(nc)
        v = variable(nc, name)
        if v.dimensions != ("time",):
            raise ValueError(f"{name} must have only dimension time")
        cells = attr(v, "cell_methods").strip()
        match = re.fullmatch(r"time:\s*(sum|mean)", cells)
        if not match:
            raise ValueError(f"unsupported cell_methods {cells!r}; require time: sum or time: mean")
        method = match.group(1)
        units = attr(v, "units")
        if units not in UNITS[method]:
            raise ValueError(f"unsupported variable units {units!r} for time: {method}; accepted: {sorted(UNITS[method])}")
        values = numbers(v, name, True)
    return cal, bounds, method, units, values


@dataclass
class AxisEncoding:
    units: str
    centers: np.ndarray
    edges: np.ndarray


def read_grid(path):
    with netcdf_file(path, "r", mmap=False) as nc:
        cal, bounds = read_axis(nc)
        time = variable(nc, "time")
        edges = variable(nc, attr(time, "bounds"))
        encoding = AxisEncoding(attr(time, "units"), time[:].copy(), edges[:].copy())
    return cal, bounds, encoding


def regular_encoding(cal, dst):
    year = year_of(cal, dst[0][0])
    origin = first(cal, year)
    edges = np.asarray([(a-origin, z-origin) for a, z in dst], dtype=np.float64)
    return AxisEncoding(f"days since {year:04d}-01-01", edges.mean(axis=1), edges)


def write_series(path, cal, dst, name, method, units, rows, encoding):
    with netcdf_file(path, "w") as nc:
        nc.Conventions = "CF-1.12"
        nc.title = "Fractional model year interval transfer"
        nc.calendar_alignment = "January 1 aligned; linear year phase; uniform source cell"
        nc.createDimension("time", len(dst))
        nc.createDimension("nv", 2)
        t = nc.createVariable("time", encoding.centers.dtype.char, ("time",))
        t.standard_name, t.axis = "time", "T"
        t.units, t.calendar, t.bounds = encoding.units, cal, "time_bounds"
        b = nc.createVariable("time_bounds", encoding.edges.dtype.char, ("time", "nv"))
        b[:] = encoding.edges
        t[:] = encoding.centers
        v = nc.createVariable(name, "d", ("time",))
        v.units, v.cell_methods, v._FillValue = units, f"time: {method}", np.float64(FILL)
        v.ancillary_variables = "known_component coverage contributor_count"
        k = nc.createVariable("known_component", "d", ("time",))
        k.units, k._FillValue = units, np.float64(FILL)
        k.long_name = f"{method} over observed portion only"
        c = nc.createVariable("coverage", "d", ("time",))
        c.units, c.long_name = "1", "observed fraction of target duration"
        n = nc.createVariable("contributor_count", "i", ("time",))
        n.units, n.long_name = "1", "number of distinct valid source cells"
        for col, var in enumerate((v, k, c, n)):
            vals = [float(row[col]) if row[col] is not None else FILL for row in rows]
            if not all(math.isfinite(x) for x in vals):
                raise ValueError("value overflows float64 output")
            if col in (0,1) and any(row[col] is not None and x == FILL for row, x in zip(rows, vals)):
                raise ValueError("output value collides with reserved fill value")
            var[:] = vals


def verify_export(path, method, budgets, dst_cal, dst):
    with netcdf_file(path, "r", mmap=False) as nc:
        vals = nc.variables["known_component"][:].copy()
        cov = nc.variables["coverage"][:].copy()
        actual_cal, actual_bounds = read_axis(nc)
        if actual_cal != dst_cal or actual_bounds != dst:
            raise ValueError("reopened target calendar or interval bounds differ from requested grid")
        use = vals != FILL
        if method == "mean":
            durations = np.array([float(z-a) for a, z in actual_bounds])
            vals = vals * cov * durations
        measured = math.fsum(float(v) for v in vals[use])
    expected = float(sum(a["input"]-a["outside"] for a in budgets.values()))
    tolerance = 1e-10 * max(1, float(sum(a["absolute_input"] for a in budgets.values())))
    residual = measured-expected
    if not math.isfinite(residual) or abs(residual) > tolerance:
        raise ValueError(f"reopened NetCDF budget failed: residual {residual} exceeds {tolerance}")
    return dict(expected_inside=expected, measured_from_netcdf=measured, residual=residual,
                tolerance=tolerance)


def execute(args):
    src_cal, src, method, units, values = read_source(args.source, args.variable)
    if args.grid:
        if args.years or args.frequency:
            raise ValueError("--grid supplies its own years and bounds")
        dst_cal, dst, encoding = read_grid(args.grid)
    else:
        if not args.years:
            raise ValueError("--calendar requires --years FIRST LAST")
        dst_cal = canonical(args.calendar)
        dst = regular(dst_cal, *args.years, args.frequency or "daily")
        encoding = regular_encoding(dst_cal, dst)
    if args.out.exists():
        raise ValueError(f"output directory already exists: {args.out}")
    trace = {i: [] for i in args.trace} if args.trace else None
    if trace is not None and any(i < 0 or i >= len(dst) for i in trace):
        raise ValueError(f"trace index outside target grid; valid indices 0..{len(dst)-1}")
    rows, budgets = remap(src_cal, src, values, method, dst_cal, dst, trace=trace)
    stage = Path(tempfile.mkdtemp(prefix=".calendar-remap-", dir=args.out.parent))
    try:
        fn = stage/"series.nc"
        write_series(fn, dst_cal, dst, args.variable, method, units, rows, encoding)
        check = verify_export(fn, method, budgets, dst_cal, dst)
        annual = {}
        for year, b in sorted(budgets.items()):
            annual[str(year)] = {k: float(v) for k,v in b.items()}
            annual[str(year)]["residual"] = float(b["allocated"]+b["outside"]-b["input"])
        report = dict(policy="fractional model year", variable=args.variable, method=method,
                      source_calendar=src_cal, target_calendar=dst_cal, variable_units=units,
                      budget_units=units if method == "sum" else f"({units}) * target day",
                      source_cells=len(src), missing_source_cells=values.count(None),
                      target_cells=len(dst), full=sum(r[2] == 1 for r in rows),
                      partial=sum(0 < r[2] < 1 for r in rows), empty=sum(r[2] == 0 for r in rows),
                      annual=annual, export_check=check)
        (stage/"budget.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        if trace is not None:
            audit = explain(trace, src_cal, src, values, method, dst_cal, dst, rows, units)
            (stage/"trace.json").write_text(json.dumps(audit, indent=2, allow_nan=False)+"\n")
        stage.rename(args.out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    print(f"{args.out}: {len(dst)} cells; {report['full']} full, {report['partial']} partial, {report['empty']} empty; reopened residual {check['residual']:.8g}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("variable")
    grid = parser.add_mutually_exclusive_group(required=True)
    grid.add_argument("--grid", type=Path, help="bounded target NetCDF3 time axis")
    grid.add_argument("--calendar", help="construct daily or monthly target cells")
    parser.add_argument("--years", nargs=2, type=int, metavar=("FIRST", "LAST"))
    parser.add_argument("--frequency", choices=("daily","monthly"))
    parser.add_argument("--trace", nargs="+", type=int, metavar="INDEX",
                        help="include exact source weights for selected zero-based target rows")
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    args = parser.parse_args(argv)
    try:
        execute(args)
    except (ValueError, OSError, TypeError, OverflowError, IndexError, EOFError) as exc:
        parser.exit(2, f"calendar-remap: {exc}\n")


if __name__ == "__main__":
    main()
