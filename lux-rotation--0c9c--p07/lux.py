#!/usr/bin/env python3
"""Reconcile logged illuminance and exhibition plans into object-level dose ledgers."""
import argparse
import bisect
import csv
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from gallery_calendar import WeeklyHours


class InputError(ValueError):
    pass


def number(value, name):
    if isinstance(value, bool):
        raise InputError(f"{name}: expected a finite non-negative number")
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        result = math.nan
    if not math.isfinite(result) or result < 0:
        raise InputError(f"{name}: expected a finite non-negative number")
    return result


def instant(value):
    try:
        value = datetime.fromisoformat(value)
        if value.utcoffset() is None:
            raise ValueError
        return value.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        raise InputError(f"timestamp requires an explicit UTC offset: {value!r}") from None


def window(row):
    a, b = instant(row["start"]), instant(row["end"])
    if b <= a:
        raise InputError("time interval must have end > start")
    return a, b


def disjoint(spans, name):
    spans.sort()
    for prev, following in zip(spans, spans[1:]):
        if prev[1] > following[0]:
            raise InputError(f"{name}: overlapping intervals")
    return spans


def profile(data, key):
    result = {}
    for mode in ("open", "closed"):
        bounds = data[key][mode]
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise InputError(f"{key}.{mode}: expected [min,max] lux")
        lo, hi = (number(x, key) for x in bounds)
        if lo > hi:
            raise InputError(f"{key}.{mode}: lower bound exceeds upper bound")
        result[mode] = (lo, hi)
    return result


def name(value, label):
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{label}: expected a nonempty name")
    return value


@dataclass
class Case:
    gap: dict
    forecast: dict
    times: list
    values: list


def read_samples(path, cases):
    readings = {key: {} for key in cases}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if set(reader.fieldnames or []) != {"case", "timestamp", "lux"} or len(reader.fieldnames) != 3:
            raise InputError("CSV headers must be case,timestamp,lux")
        for row in reader:
            try:
                if None in row or row["case"] not in readings:
                    raise InputError("unknown case or extra CSV field")
                t = instant(row["timestamp"])
                v = number(row["lux"], "lux")
                previous = readings[row["case"]].setdefault(t, v)
                if v != previous:
                    raise InputError("conflicting readings for the same instant")
            except InputError as err:
                raise InputError(f"CSV line {reader.line_num}: {err}") from err
    for key, by_time in readings.items():
        cases[key].times = sorted(by_time)
        cases[key].values = [by_time[t] for t in cases[key].times]


def hours(a, b):
    return (b-a).total_seconds()/3600


@dataclass(frozen=True)
class Segment:
    start: datetime
    end: datetime
    case: str
    gallery: str
    method: str
    low0: float
    low1: float
    high0: float
    high1: float
    source_start: datetime | None = None
    source_end: datetime | None = None

    def dose(self, high):
        """Exact trapezoid of decimal endpoint levels over integer microseconds."""
        a, b = (self.high0, self.high1) if high else (self.low0, self.low1)
        micros = (self.end-self.start) // timedelta(microseconds=1)
        return (Fraction(str(a)) + Fraction(str(b))) * micros / 7_200_000_000

    def crossing(self, need, high):
        """Bisection of the monotone integral, also valid for flat/zero slopes."""
        left, right = 0., 1.
        a, b = (self.high0, self.high1) if high else (self.low0, self.low1)
        duration = hours(self.start, self.end)
        for _ in range(55):
            x = (left+right)/2
            if duration*x*(a+(b-a)*x/2) >= need:
                right = x
            else:
                left = x
        return self.start+(self.end-self.start)*right


def segments(a, b, case_name, case, open_edges, as_of, max_gap):
    # Ignore any post-cutoff readings, including a right interpolation endpoint.
    last = bisect.bisect_right(case.times, as_of)
    ia = bisect.bisect_right(case.times, a, hi=last)
    ib = bisect.bisect_left(case.times, b, hi=last)
    cuts = {a, b, *case.times[ia:ib]}
    cuts.update(open_edges[bisect.bisect_right(open_edges, a):bisect.bisect_left(open_edges, b)])
    if a < as_of < b:
        cuts.add(as_of)
    cuts = sorted(cuts)
    for start, end in zip(cuts, cuts[1:]):
        mode = "open" if bisect.bisect_right(open_edges, start) % 2 else "closed"
        basic = (start, end, case_name, mode)
        if start >= as_of:
            lo, hi = case.forecast[mode]
            yield Segment(*basic, "forecast", lo, lo, hi, hi)
            continue
        right = bisect.bisect_right(case.times, start, hi=last)
        p = case.times[right-1] if right else None
        q = case.times[right] if right < last else None
        if p is not None and q is not None and (q-p).total_seconds() <= max_gap:
            v, w = case.values[right-1:right+1]
            def lerp(t):
                return v+(w-v)*((t-p)/(q-p))
            v0, v1 = lerp(start), lerp(end)
            yield Segment(*basic, "interpolated", v0, v1, v0, v1, p, q)
        else:
            reason = "long_gap" if p is not None and q is not None else "unbracketed"
            lo, hi = case.gap[mode]
            yield Segment(*basic, reason, lo, lo, hi, hi, p, q)


def reconcile(config, data):
    zone = ZoneInfo(config["timezone"])
    as_of, horizon = instant(config["as_of"]), instant(config["forecast_until"])
    if horizon < as_of:
        raise InputError("forecast_until precedes as_of")
    gap = number(config["max_gap_minutes"], "max_gap_minutes")*60
    if gap <= 0:
        raise InputError("max_gap_minutes must be positive")
    if ("open_periods" in config) == ("calendar" in config):
        raise InputError("supply exactly one of open_periods or calendar")
    calendar = WeeklyHours(config["calendar"],zone) if "calendar" in config else None
    open_spans = disjoint([window(row) for row in config.get("open_periods",[])], "open_periods")
    edges = [edge for span in open_spans for edge in span]
    cases = {name(k,"case"): Case(profile(v,"gap_lux"), profile(v,"forecast_lux"), [], [])
             for k,v in config["cases"].items()}
    if not cases:
        raise InputError("cases must contain at least one case")
    read_samples(data, cases)

    def stamp(t):
        return t.astimezone(zone).isoformat() if t is not None else None

    def cross_record(t, method):
        return {"time": stamp(t), "method": method}

    results = []
    seen = set()
    for obj in config["objects"]:
        ident = name(obj["id"], "object id")
        if ident in seen:
            raise InputError(f"duplicate object id: {ident}")
        seen.add(ident)
        budget = number(obj["budget_lxh"], "budget_lxh")
        if not budget:
            raise InputError("budget_lxh must be positive")
        prior = number(obj["prior_lxh"], "prior_lxh")
        spans = []
        for placement in obj["placements"]:
            case_name = placement["case"]
            if case_name not in cases:
                raise InputError(f"{ident}: unknown case {case_name}")
            spans.append((*window(placement), case_name))
        if not spans:
            raise InputError(f"{ident}: no placements")
        disjoint(spans, ident)
        target = Fraction(str(budget))
        total = [Fraction(str(prior))]*2
        at_cutoff = total.copy()
        covered = missing = 0.
        closed_historical = [Fraction(0), Fraction(0)]
        limit = [{"time": None, "method": "already_in_prior"} if prior >= budget else None for _ in range(2)]
        rows = []
        for a, b, case_name in spans:
            if a >= horizon:
                continue
            end = min(b,horizon)
            case_edges = calendar.edges(a,end) if calendar else edges
            for seg in segments(a, end, case_name, cases[case_name], case_edges, as_of, gap):
                doses = [seg.dose(False), seg.dose(True)]
                if not all(math.isfinite(v) for v in doses):
                    raise InputError("dose out of numeric range")
                for i, dose in enumerate(doses):
                    following = total[i]+dose
                    if not math.isfinite(following):
                        raise InputError("total dose out of numeric range")
                    if limit[i] is None and following >= target:
                        if following == target:
                            when = seg.end
                        else:
                            when = seg.crossing(float(target-total[i]), bool(i))
                        limit[i] = cross_record(when, seg.method)
                    total[i] = following
                if seg.method != "forecast":
                    at_cutoff = total.copy()
                    if seg.method == "interpolated":
                        covered += hours(seg.start,seg.end)
                    else:
                        missing += hours(seg.start,seg.end)
                    if seg.gallery == "closed":
                        closed_historical = [x+y for x,y in zip(closed_historical,doses)]
                rows.append(dict(case=seg.case, start=stamp(seg.start), end=stamp(seg.end),
                                 gallery=seg.gallery, method=seg.method,
                                 source_start=stamp(seg.source_start), source_end=stamp(seg.source_end),
                                 lux_lower_endpoints=[seg.low0,seg.low1], lux_upper_endpoints=[seg.high0,seg.high1],
                                 dose_lxh=list(map(float, doses)), cumulative_lxh=list(map(float, total))))
        status = ("reached" if at_cutoff[0] >= target else
                  "possibly_reached" if at_cutoff[1] >= target else "below")
        results.append(dict(id=ident, budget_lxh=budget, prior_lxh=prior, status_at_cutoff=status,
                            historical_lxh=list(map(float, at_cutoff)), historical_closed_lxh=list(map(float, closed_historical)),
                            interpolated_hours=covered, missing_hours=missing,
                            end_of_plan_lxh=list(map(float,total)), earliest_crossing=limit[1], latest_crossing=limit[0],
                            ledger=rows))
    if not results:
        raise InputError("objects must contain at least one object")
    return dict(format_version=1, timezone=config["timezone"], as_of=stamp(as_of),
                forecast_until=stamp(horizon), objects=results)


def print_summary(report):
    print(f"Lux Rotation  |  {report['timezone']}  |  through {report['as_of']}")
    print(f"Projection horizon {report['forecast_until']}")
    for obj in report["objects"]:
        print(f"\n{obj['id']}   {obj['status_at_cutoff']}   budget {obj['budget_lxh']:g} lx·h")
        for label, key in [("Historical + prior", "historical_lxh"), ("After-hours historical", "historical_closed_lxh"),
                           ("At plan end", "end_of_plan_lxh")]:
            lo,hi = obj[key]
            print(f"  {label:<23} {lo:.3f} .. {hi:.3f} lx·h")
        print(f"  Coverage                {obj['interpolated_hours']:.3f} h interpolated, {obj['missing_hours']:.3f} h missing")
        for key in ("earliest_crossing","latest_crossing"):
            event = obj[key]
            value = "not reached within plan" if event is None else (event["time"] or "before first placement") + " ("+event["method"]+")"
            print(f"  {key.replace('_',' '):<23} {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="exhibition plan JSON")
    parser.add_argument("readings", type=Path, help="logger CSV with case,timestamp,lux")
    parser.add_argument("--json", action="store_true", help="emit detailed audit ledger as JSON")
    args = parser.parse_args()
    try:
        config = json.loads(args.plan.read_text(encoding="utf-8"))
        report = reconcile(config, args.readings)
    except (InputError, OSError, OverflowError, ValueError, TypeError, KeyError, AttributeError, ZoneInfoNotFoundError, csv.Error) as err:
        parser.exit(2, f"input error: {err}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        print_summary(report)


if __name__ == "__main__":
    main()
