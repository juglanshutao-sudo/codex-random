"""Daily hydrograph separation with auditable UKIH-style block minima."""
import argparse
import csv
import json
import math
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.sax.saxutils import escape

DAY = timedelta(days=1)
FIELDS = {"monitoring_location_id", "parameter_code", "statistic_id", "time", "value", "unit_of_measure"}


@dataclass
class Day:
    time: date
    flow: Decimal | None
    approval: str = ""
    qualifier: str = ""
    status: str = "missing_row"
    segment: int | None = None
    base: Decimal | None = None
    left: date | None = None
    right: date | None = None
    clipped: bool = False

    @property
    def quick(self):
        return None if self.base is None else self.flow - self.base


def iso(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(f"expected YYYY-MM-DD, got {value!r}")
    return parsed


def load_days(path, station, start, end):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not FIELDS.issubset(fields):
            raise ValueError("CSV requires unique fields including " + ", ".join(sorted(FIELDS)))
        series = set()
        stations = set()
        records = {}
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"row {reader.line_num}: column count differs from header")
            if (row["parameter_code"], row["statistic_id"]) != ("00060", "00003"):
                continue
            site = row["monitoring_location_id"].strip()
            if station and site != station:
                continue
            if not site:
                raise ValueError(f"row {reader.line_num}: missing station")
            when = iso(row["time"].strip())
            if (start and when < start) or (end and when > end):
                continue
            stations.add(site)
            if len(stations) > 1:
                raise ValueError("multiple stations; select one with --station")
            series.add((row.get("time_series_id", "") or "").strip())
            if len(series) > 1:
                raise ValueError("multiple time series in selection; provide one series")
            if row["unit_of_measure"].strip() != "ft^3/s":
                raise ValueError(f"row {reader.line_num}: expected USGS 00060 unit ft^3/s")
            if when in records:
                raise ValueError(f"duplicate station-day {when}")
            raw = row["value"].strip()
            flow = Decimal(raw) if raw else None
            if flow is not None and (not flow.is_finite() or flow < 0 or flow > 10**12):
                raise ValueError(f"row {reader.line_num}: invalid discharge {raw}")
            records[when] = Day(when, flow, row.get("approval_status", ""), row.get("qualifier", ""),
                                "missing_value" if flow is None else "outside_anchors")
    if not records:
        raise ValueError("no matching USGS 00060/00003 station-days in the selected dates")
    lower, upper = start or min(records), end or max(records)
    return stations.pop(), [records.get(lower + i * DAY, Day(lower + i * DAY, None))
                            for i in range((upper - lower).days + 1)]


def separate(days, width, factor, phase=0):
    blocks = []
    segment = 0
    cursor = 0
    while cursor < len(days):
        if days[cursor].flow is None:
            cursor += 1
            continue
        first = cursor
        segment += 1
        while cursor < len(days) and days[cursor].flow is not None:
            days[cursor].segment = segment
            cursor += 1
        minima = []
        details = []
        aligned = min(first + phase, cursor)
        if first < aligned:
            minimum = min(range(first, aligned), key=lambda i: days[i].flow)
            blocks.append(dict(segment=segment, block=0, start=days[first].time,
                               end=days[aligned-1].time, minimum_day=days[minimum].time,
                               minimum=days[minimum].flow, previous=None, scaled=None, following=None,
                               decision="leading_partial"))
        for begin in range(aligned, cursor, width):
            stop = min(begin + width, cursor)
            minimum = min(range(begin, stop), key=lambda i: days[i].flow)
            complete = stop - begin == width
            if complete:
                minima.append(minimum)
            details.append(dict(segment=segment, block=len(details)+1, start=days[begin].time,
                                end=days[stop-1].time, minimum_day=days[minimum].time,
                                minimum=days[minimum].flow, previous=None, scaled=None, following=None,
                                decision="edge" if complete else "partial"))
        anchors = []
        for i in range(1, len(minima)-1):
            previous, center, following = minima[i-1:i+2]
            scaled = factor * days[center].flow
            accepted = scaled < min(days[previous].flow, days[following].flow)
            details[i].update(previous=days[previous].flow, scaled=scaled,
                              following=days[following].flow, decision="turn" if accepted else "pass")
            if accepted:
                anchors.append(center)
        for left, right in zip(anchors, anchors[1:]):
            for idx in range(left, right+1):
                day = days[idx]
                raw = days[left].flow + ((days[right].flow - days[left].flow) * (idx-left)
                                         / (right-left))
                day.base = min(raw, day.flow)
                day.clipped = raw > day.flow
                day.left, day.right = days[left].time, days[right].time
                day.status = "estimated"
            for idx in (left, right):
                days[idx].status = "turn"
                days[idx].left = days[idx].right = days[idx].time
        # A single detected minimum remains an observation, even when
        # a second anchor is unavailable to support an interpolated span.
        if len(anchors) == 1:
            days[anchors[0]].status = "turn"
        blocks.extend(details)
    return blocks


def summarize(station, days, blocks, width, factor):
    supported = [day for day in days if day.base is not None]
    flow_sum = sum(day.flow for day in supported)
    base_sum = sum(day.base for day in supported)
    return dict(station=station, unit="ft^3/s", start=str(days[0].time), end=str(days[-1].time),
                block_days=width, factor=str(factor), calendar_days=len(days),
                observed_days=sum(d.flow is not None for d in days), supported_days=len(supported),
                turning_blocks=sum(b["decision"] == "turn" for b in blocks),
                linked_turns=sum(d.status == "turn" for d in supported),
                isolated_turns=sum(d.status == "turn" and d.base is None for d in days),
                clipped_days=sum(d.clipped for d in supported), segments=max((d.segment or 0 for d in days)),
                supported_total_ft3=float(flow_sum*86400), estimated_base_ft3=float(base_sum*86400),
                bfi=float(base_sum/flow_sum) if flow_sum else None)


def chart(days, summary):
    width, height = 880, 245
    x0, y0 = 80, 130
    peak = float(max((d.flow for d in days if d.flow is not None), default=1)) or 1
    step = 10 ** math.floor(math.log10(peak))
    roof = math.ceil(peak/step)*step
    x = lambda i: x0 + width*i/max(1, len(days)-1)
    y = lambda v: y0 + height*(1-float(v)/roof)
    station = escape(summary["station"])
    bfi = "—" if summary["bfi"] is None else f'{summary["bfi"]:.3f}'
    phase_note = f'   ·   block offset {summary["phase"]} d' if summary.get("phase") else ""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="454" viewBox="0 0 1000 454" role="img">',
             f'<title>{station} · daily hydrograph separation</title>',
             f'<desc>Observed flow and estimated base flow. BFI {bfi}. Dates {summary["start"]} through {summary["end"]}. Unsupported dates have no base-flow line.</desc>',
             '<rect width="100%" height="100%" fill="#f7faf8"/>',
             '<g font-family="system-ui, sans-serif" fill="#183c40">',
             f'<text x="80" y="43" font-size="26" font-weight="bold">Daily hydrograph · {station}</text>',
             f'<text x="80" y="77" font-size="17">BFI {bfi}   ·   {summary["supported_days"]} of {len(days)} days supported{phase_note}</text>',
             '<text x="80" y="109" font-size="15">Discharge (ft³/s)</text>']
    observed = [(i, d) for i, d in enumerate(days) if d.flow is not None]
    if observed:
        peak_idx, peak_day = max(observed, key=lambda pair: pair[1].flow)
        peak_label = f"Peak: {peak_day.time} · {peak_day.flow} ft³/s"
        parts += [f'<text x="960" y="109" text-anchor="end" font-size="15">{peak_label}</text>',
                  f'<path d="M{x(peak_idx):.2f} {y0}v{height}" stroke="#80501a" stroke-dasharray="3 5"><title>{peak_label}</title></path>']
    # Reserve the widths of the full ISO labels at both endpoints.
    last_tick = x0 + 55
    for i, d in enumerate(days):
        position = x(i)
        if d.time.day == 1 and position-last_tick >= 65 and x0+width-position >= 115:
            parts += [f'<path d="M{position:.2f} {y0+height}v6" stroke="#657770"/>',
                      f'<text x="{position:.2f}" y="404" text-anchor="middle" font-size="12">{d.time:%Y-%m}</text>']
            last_tick = position
    for i in range(5):
        level = roof*i/4
        yy = y(level)
        parts += [f'<path d="M{x0} {yy}h{width}" stroke="#cddbd8"/>',
                  f'<text x="69" y="{yy+4}" text-anchor="end" font-size="13">{level:g}</text>']
    for attr, color, weight in (("flow", "#97601e", 1.8), ("base", "#00686b", 2.7)):
        commands = []
        active = False
        for idx, day in enumerate(days):
            value = getattr(day, attr)
            if value is None:
                active = False
                continue
            commands.append(f'{"L" if active else "M"}{x(idx):.2f} {y(value):.2f}')
            if not active and (idx + 1 == len(days) or getattr(days[idx+1], attr) is None):
                parts.append(f'<circle cx="{x(idx):.2f}" cy="{y(value):.2f}" r="2" fill="{color}"/>')
            active = True
        parts.append(f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="{weight}"/>')
    for idx, day in enumerate(days):
        if day.status == "turn":
            isolated = day.base is None
            label = "Isolated turn" if isolated else "Linked turn"
            fill = "#ffffff" if isolated else "#00686b"
            parts.append(f'<circle cx="{x(idx):.2f}" cy="{y(day.flow):.2f}" r="3" fill="{fill}" stroke="#00686b"><title>{label}: {day.time}</title></circle>')
    parts += [f'<text x="80" y="406">{days[0].time}</text>',
              f'<text x="960" y="406" text-anchor="end">{days[-1].time}</text>',
              '<text x="80" y="436" fill="#80501a">━ Observed total</text>',
              '<text x="280" y="436" fill="#00686b">━ Estimated base flow   • Linked turn   ○ Isolated turn</text></g></svg>']
    return "\n".join(parts)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_phase_comparison(folder, days, summary):
    """Compare estimates on identical dates; keep unsupported and zero distinct."""
    width = summary["block_days"]
    selected = summary.get("phase", 0)
    profiles = []
    rows = []
    for offset in range(width):
        if offset == selected:
            current, stats = days, summary
        else:
            current = [Day(d.time, d.flow, status="outside_anchors") for d in days]
            blocks = separate(current, width, Decimal(summary["factor"]), offset)
            stats = summarize(summary["station"], current, blocks, width, Decimal(summary["factor"]))
        bases = [d.base for d in current]
        supported = [d.time for d in current if d.base is not None]
        profiles.append(bases)
        rows.append(dict(phase=offset, supported_days=len(supported),
                         first_supported=supported[0] if supported else None,
                         last_supported=supported[-1] if supported else None,
                         turns=stats["turning_blocks"], isolated_turns=stats["isolated_turns"],
                         own_bfi=stats["bfi"]))

    common = [idx for idx, vals in enumerate(zip(*profiles)) if all(v is not None for v in vals)]
    common_days = set(common)
    common_flow = sum(days[idx].flow for idx in common)
    for row, bases in zip(rows, profiles):
        base_sum = sum(bases[idx] for idx in common)
        row.update(common_days=len(common), common_total_ft3=common_flow*86400,
                   common_base_ft3=base_sum*86400, common_bfi=base_sum/common_flow if common_flow else None)
    write_csv(folder/"phase-summary.csv", rows[0].keys(), rows)

    base_fields = [f"base_{idx}" for idx in range(width)]
    with (folder/"phase-daily.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["time", "total", "supported_phases", "common", "common_min",
                         "common_max", "common_spread", *base_fields])
        for idx, values in enumerate(zip(*profiles)):
            supported = sum(value is not None for value in values)
            low = high = spread = None
            if idx in common_days:
                low, high = min(values), max(values)
                spread = high-low
            writer.writerow([days[idx].time, days[idx].flow, supported, idx in common_days,
                             low, high, spread, *values])
    return rows


def publish(dest, days, blocks, summary, compare=False):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise ValueError(f"destination already exists: {dest}")
    temp = Path(tempfile.mkdtemp(prefix=".baseflow-", dir=dest.parent))
    try:
        rows = [dict(time=d.time, total=d.flow, base=d.base, quick=d.quick, status=d.status,
                     segment=d.segment, left_turn=d.left, right_turn=d.right, clipped=d.clipped,
                     approval=d.approval, qualifier=d.qualifier) for d in days]
        write_csv(temp/"daily.csv", rows[0].keys(), rows)
        write_csv(temp/"blocks.csv", ("segment","block","start","end","minimum_day","minimum",
                  "previous","scaled","following","decision"), blocks)
        (temp/"summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
        (temp/"hydrograph.svg").write_text(chart(days, summary)+"\n", encoding="utf-8")
        phases = write_phase_comparison(temp, days, summary) if compare else None
        os.rename(temp, dest)
        return phases
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="USGS daily observations CSV")
    cli.add_argument("output", type=Path, help="new output directory")
    cli.add_argument("--station", help="monitoring_location_id to select")
    cli.add_argument("--start", type=iso, help="inclusive ISO calendar date")
    cli.add_argument("--end", type=iso, help="inclusive ISO calendar date")
    cli.add_argument("--block-days", type=int, default=5)
    cli.add_argument("--factor", default="0.9")
    cli.add_argument("--phase", type=int, default=0,
                     help="days skipped before the first full block of EACH uninterrupted run")
    cli.add_argument("--compare-phases", action="store_true",
                     help="write all block offsets and compare BFIs on shared supported dates")
    args = cli.parse_args()
    try:
        factor = Decimal(args.factor)
        if not factor.is_finite() or not 0 < factor <= 1 or args.block_days < 1:
            raise ValueError("require 0 < factor <= 1 and block-days >= 1")
        if args.start and args.end and args.start > args.end:
            raise ValueError("start must be on or before end")
        site, days = load_days(args.input, args.station, args.start, args.end)
        if not 0 <= args.phase < args.block_days:
            raise ValueError("phase must satisfy 0 <= phase < block-days")
        if args.compare_phases and args.block_days > len(days):
            raise ValueError("comparison requires at least one full block length in the calendar range")
        blocks = separate(days, args.block_days, factor, args.phase)
        summary = summarize(site, days, blocks, args.block_days, factor)
        if args.phase:
            summary["phase"] = args.phase
        phases = publish(args.output, days, blocks, summary, args.compare_phases)
        if phases:
            ratios = [p["common_bfi"] for p in phases if p["common_bfi"] is not None]
            bounds = f"{min(ratios):.6f} to {max(ratios):.6f}" if ratios else "undefined"
            print(f'{len(phases)} phases · {phases[0]["common_days"]} shared days · common BFI {bounds}')
        print(f'{site} · {summary["supported_days"]}/{len(days)} days supported · BFI {summary["bfi"]} · {args.output}')
    except (ValueError, InvalidOperation, OSError, csv.Error) as exc:
        cli.exit(2, f"baseflow: {exc}\n")


if __name__ == "__main__":
    main()
