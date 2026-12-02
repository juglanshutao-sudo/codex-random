"""Read-only CF time seam inspection, version 1.0."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import tempfile

import cftime
from netCDF4 import Dataset
import numpy as np

CALENDARS = {
    "gregorian": "standard", "standard": "standard",
    "proleptic_gregorian": "proleptic_gregorian", "julian": "julian",
    "365_day": "noleap", "noleap": "noleap", "366_day": "all_leap",
    "all_leap": "all_leap", "360_day": "360_day",
}
MICROSECONDS = {"day": 86400000000, "hour": 3600000000, "minute": 60000000,
                "second": 1000000, "millisecond": 1000, "microsecond": 1}
ORIGIN = "microseconds since 0001-01-01 00:00:00"


def label(tick, calendar):
    return cftime.num2date(tick, ORIGIN, calendar).isoformat()


def units_transform(units, calendar):
    match = re.fullmatch(r"(days?|hours?|minutes?|seconds?|milliseconds?|microseconds?)\s+since\s+(.+)",
                         units.strip(), flags=re.I)
    if not match:
        raise ValueError(f"unsupported absolute time units {units!r}")
    epoch = match[2]
    stamp = re.fullmatch(
        r"(\d{1,4})-(\d{1,2})-(\d{1,2})"
        r"(?:[ T](\d{1,2}):(\d{1,2})(?::(\d{1,2})(?:\.(\d+))?)?)?"
        r"\s*(?:Z|UTC|([+-])(\d{1,2})(?::?(\d{2}))?)?", epoch, re.I)
    if not stamp:
        raise ValueError(f"unrecognized reference timestamp {epoch!r}")
    year,month,day,hour,minute,second,fraction,sign,offset_h,offset_m = stamp.groups()
    if fraction and fraction[6:].strip("0"):
        raise ValueError("reference instant exceeds one-microsecond resolution")
    if int(offset_h or 0)>23 or int(offset_m or 0)>59:
        raise ValueError("invalid timezone offset")
    offset = f"{sign or '+'}{int(offset_h or 0):02d}:{int(offset_m or 0):02d}"
    canonical = (f"{int(year):04d}-{int(month):02d}-{int(day):02d} "
                 f"{int(hour or 0):02d}:{int(minute or 0):02d}:{int(second or 0):02d}."
                 f"{(fraction or '0')[:6]} {offset}")
    start = cftime.num2date(0, f"seconds since {canonical}", calendar)
    if not 1 <= start.year <= 9999:
        raise ValueError("reference year outside 1..9999")
    base = int(cftime.date2num(start, ORIGIN, calendar, longdouble=True))
    return base, MICROSECONDS[match[1].lower().rstrip("s")]


def read_numeric(ds, name, reads):
    var = ds.variables[name]
    if var.dtype.kind not in "uif":
        raise ValueError(f"{name}: expected numeric values")
    var.set_auto_maskandscale(False)
    raw = var[:]
    var.set_auto_maskandscale(True)
    values = var[:]
    reads.append(name)
    if np.any(np.ma.getmaskarray(values)) or not np.isfinite(values).all():
        raise ValueError(f"{name}: missing or nonfinite coordinate/bound")
    return np.asarray(raw), np.asarray(values)


@dataclass
class Sample:
    source: tuple
    tick: int
    bounds: tuple | None
    raw: int | float
    raw_bounds: list | None


def read_shard(path, coord):
    with Dataset(path, "r") as ds:
        if coord not in ds.variables:
            raise ValueError(f"missing coordinate {coord!r}")
        var = ds.variables[coord]
        if len(var.dimensions) != 1 or len(var) == 0:
            raise ValueError("time coordinate must be a nonempty one-dimensional array")
        if any(k in var.ncattrs() for k in ("climatology","month_lengths","leap_year","leap_month")):
            raise ValueError("climatology and custom calendars require a separate interpretation")
        if "units_metadata" in var.ncattrs() and var.units_metadata.strip() != "leap_seconds: none":
            raise ValueError("time scale with uncertain or explicit leap seconds is unsupported")
        raw_calendar = getattr(var, "calendar", "standard")
        calendar = CALENDARS.get(raw_calendar)
        if calendar is None:
            raise ValueError(f"unsupported calendar {raw_calendar!r}")
        units = getattr(var, "units", "")
        base, scale = units_transform(units, calendar)
        def tick(value):
            t = round(base + Fraction(value.item()) * scale)
            if t < 0 or t >= 316224000000000000:
                raise ValueError("time outside supported common-era range")
            if not 1 <= cftime.num2date(t, ORIGIN, calendar).year <= 9999:
                raise ValueError("time outside years 1..9999")
            return t
        reads = []
        raw, values = read_numeric(ds, coord, reads)
        times = [tick(x) for x in values]
        direction = set(np.sign(b-a) for a,b in zip(times,times[1:]) if a != b)
        if len(direction) > 1:
            raise ValueError("coordinate changes direction inside the file")
        edge_name = getattr(var,"bounds",None)
        bounds = [None] * len(times)
        raw_bounds = [None] * len(times)
        if edge_name is not None:
            if edge_name not in ds.variables:
                raise ValueError(f"missing bounds variable {edge_name!r}")
            edges = ds.variables[edge_name]
            if (len(edges.dimensions) != 2 or edges.dimensions[0] != var.dimensions[0]
                    or edges.dimensions[0] == edges.dimensions[1] or edges.shape != (len(times),2)):
                raise ValueError("expected bounds lay-out (time_dimension, two_vertices)")
            if getattr(edges,"units",units) != units or CALENDARS.get(getattr(edges,"calendar",raw_calendar)) != calendar:
                raise ValueError("bounds units or calendar conflict with the coordinate")
            edge_raw, edge_values = read_numeric(ds, edge_name, reads)
            raw_bounds = edge_raw.tolist()
            for i,(lo_value,hi_value) in enumerate(edge_values):
                first, last = tick(lo_value), tick(hi_value)
                if first == last or (direction and np.sign(last-first) not in direction):
                    raise ValueError(f"row {i}: zero-width or incorrectly oriented bounds")
                lo, hi = sorted((first,last))
                if not lo <= times[i] <= hi:
                    raise ValueError(f"row {i}: coordinate outside its bounds")
                bounds[i] = (lo,hi)
        samples = [Sample((str(path), i), t, bounds[i], raw[i].item(), raw_bounds[i])
                   for i,t in enumerate(times)]
        meta = {"file": str(path), "format": ds.file_format, "units": units, "declared_calendar": raw_calendar,
                "calendar": calendar, "coordinate": coord, "bounds": edge_name, "variables_read": reads}
        return meta, samples


def coverage(samples, calendar):
    starts, ends = defaultdict(set), defaultdict(set)
    for s in samples:
        if s.bounds:
            lo,hi=s.bounds
            starts[lo].add(s.source)
            ends[hi].add(s.source)
    endpoints = sorted(starts.keys() | ends.keys())
    active = set()
    spans = []
    for left,right in zip(endpoints,endpoints[1:]):
        active.difference_update(ends[left])
        active.update(starts[left])
        span = {"start":label(left,calendar), "end":label(right,calendar), "duration_us":right-left,
                "kind": "gap" if not active else "single" if len(active)==1 else "overlap",
                "sources": sorted(active)}
        if not active:
            span.update(left_sources=sorted(ends[left]), right_sources=sorted(starts[right]))
        spans.append(span)
    return spans


def interval_budget(spans):
    """Exact duration accounting inside the observed envelope of bounded rows."""
    if not spans:
        return None
    totals = defaultdict(int)
    for span in spans:
        totals[len(span["sources"])] += span["duration_us"]
    return {
        "envelope_us": sum(totals.values()),
        "gap_us": totals.get(0,0),
        "union_us": sum(t for k,t in totals.items() if k),
        "overlap_us": sum(t for k,t in totals.items() if k>1),
        "redundant_row_us": sum((k-1)*t for k,t in totals.items() if k>1),
        "by_source_count_us": dict(sorted(totals.items())),
    }


def group_report(calendar, samples, step):
    samples = sorted(samples,key=lambda s:(s.tick,s.source))
    centers = defaultdict(list)
    points = defaultdict(list)
    rows = []
    for s in samples:
        centers[s.tick].append(s.source)
        if s.bounds is None:
            points[s.tick].append(s.source)
        row = {"source":s.source,"time":label(s.tick,calendar),"raw":s.raw,"raw_bounds":s.raw_bounds}
        if s.bounds:
            row["bounds"]=[label(t,calendar) for t in s.bounds]
        rows.append(row)
    duplicates=[{"time":label(t,calendar),"sources":refs} for t,refs in centers.items() if len(refs)>1]
    spans = coverage(samples,calendar)
    issues = sorted({s["kind"] for s in spans if s["kind"] != "single"})
    if duplicates:
        issues.append("duplicate_times")
    if points and any(s.bounds for s in samples):
        issues.append("mixed_bounds")
    spacing=[]
    point_times=sorted(points)
    for left,right in zip(point_times,point_times[1:]):
        delta=right-left
        entry={"seconds":delta//1000000 if delta%1000000==0 else delta/1000000,
               "left_sources":points[left], "right_sources":points[right]}
        if step and delta != step:
            if delta%step==0:
                entry["missing_grid_points"]=delta//step-1
            else:
                entry["off_grid"]=True
            if "unexpected_spacing" not in issues:
                issues.append("unexpected_spacing")
        spacing.append(entry)
    return {"calendar":calendar,"rows":rows,"coverage":spans,"interval_budget":interval_budget(spans),"duplicates":duplicates,
            "spacing":spacing,"issues":issues}


def audit(paths,coord="time",step=None):
    files, errors, groups, seen = [], [], defaultdict(list), set()
    for path in sorted(paths,key=str):
        try:
            key = path.resolve()
            if key in seen:
                raise ValueError("same input supplied more than once")
            seen.add(key)
            meta,samples = read_shard(path,coord)
            files.append(meta)
            groups[meta["calendar"]].extend(samples)
        except (OSError, ValueError, TypeError, OverflowError, RuntimeError, IndexError, AttributeError) as exc:
            errors.append({"file":str(path),"reason":str(exc)})
    reports=[group_report(cal,samples,step) for cal,samples in sorted(groups.items())]
    issues = ["incomparable_calendars"] if len(groups)>1 else []
    status = "invalid" if errors else "inspect" if issues or any(g["issues"] for g in reports) else "ordered"
    order = [r["source"] for r in reports[0]["rows"]] if status=="ordered" and reports else None
    return {"schema":"cf-seams/1","resolution":"microsecond (ties to even)","status":status,
            "step_microseconds":step,"files":files,"errors":errors,"issues":issues,"groups":reports,"safe_order":order}


def save_report(path, report):
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=path.parent,
                                     prefix=".cf-seams-",suffix=".tmp",delete=False) as stream:
        tmp=Path(stream.name)
        try:
            json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False)
            stream.write("\n")
            stream.flush()
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description="Inspect source-row evidence before concatenating a CF time axis.")
    parser.add_argument("files",type=Path,nargs="+")
    parser.add_argument("--time",default="time",help="1-D time coordinate in the root group")
    parser.add_argument("--step-seconds",help="expected fixed interval for point samples, in seconds")
    parser.add_argument("--json",type=Path,help="save the full, reopenable evidence report")
    args=parser.parse_args()
    step=None
    if args.step_seconds is not None:
        try:
            q=Decimal(args.step_seconds)*1000000
            if not q.is_finite() or not 0<q<=316224000000000000 or q!=q.to_integral_value():
                raise ValueError
            step=int(q)
        except (InvalidOperation,ValueError,OverflowError):
            parser.error("--step-seconds must be positive and representable in whole microseconds")
    if args.json and any(args.json.resolve()==p.resolve() for p in args.files):
        parser.error("report path is also an input")
    report=audit(args.files,args.time,step)
    print(f'{report["status"]} | {len(report["files"])} readable shard(s) | row indices start at 0')
    for e in report["errors"]:
        print(f'{e["file"]}: {e["reason"]}',file=sys.stderr)
    for g in report["groups"]:
        print(f'{g["calendar"]}: {len(g["rows"])} rows | {", ".join(g["issues"]) or "ordered"}')
        for span in g["coverage"]:
            if span["kind"]!="single":
                sources=span["sources"] or span["left_sources"]+span["right_sources"]
                print(f'  {span["kind"]} {span["start"]} .. {span["end"]}: {sources}')
        for d in g["duplicates"]:
            print(f'  duplicate {d["time"]}: {d["sources"]}')
        for d in g["spacing"]:
            if d.get("off_grid") or d.get("missing_grid_points"):
                print(f'  spacing {d["seconds"]} s: {d["left_sources"]} -> {d["right_sources"]}')
    for issue in report["issues"]:
        print(issue)
    if report["safe_order"] is not None:
        # Contiguous source runs keep terminal output readable. Full row order is in JSON.
        order=report["safe_order"]
        begin=last=order[0]
        direction=0
        for current in order[1:]+[None]:
            delta = current[1]-last[1] if current and current[0]==last[0] else 0
            if abs(delta)==1 and direction in (0,delta):
                direction=delta
                last=current
                continue
            print(f'  {begin[0]} rows {begin[1]}..{last[1]}')
            begin=last=current
            direction=0
    if args.json:
        try:
            save_report(args.json,report)
        except OSError as exc:
            print(f"cannot save report: {exc}",file=sys.stderr)
            return 2
        print(f"report: {args.json}")
    return {"ordered":0, "inspect":1, "invalid":2}[report["status"]]

if __name__=="__main__":
    sys.exit(main())
