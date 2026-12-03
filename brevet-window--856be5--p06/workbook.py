"""Printable text and CSV reports from one validated snapshot."""
import csv
import io
import os
import tempfile
from datetime import timedelta
import textwrap
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from brevet import ROLES, coverage

RULES = {
    "START": ("Organizer-set start. Check-in remains open for 60 elapsed minutes.", "https://rusa.org/pages/rulesForRiders"),
    "PACE": ("Intermediate controls are untimed. Follow route order and collect authorized proof.", "https://rusa.org/pages/rulesForRiders"),
    "EARLY": ("First 60 km: intermediate closing offset is 60 min plus 3 min per timing km.", "https://rusa.org/pages/acp-brevet-control-times-calculator"),
    "BANDS": ("Sum segment times, then round to the nearest minute. Maximum speeds are 34/32/30/28/26 km/h; minimum speeds 15/15/15/11.428/13.333.", "https://rusa.org/pages/acp-brevet-control-times-calculator"),
    "KM": ("Convert miles to km, truncate timing km; preserve actual route distance.", "https://rusa.org/pages/acp-brevet-control-times-calculator"),
    "FINISH": ("Calculate opening on the scheduled distance; apply the fixed ACP time limit from official start.", "https://rusa.org/pages/rulesForRiders"),
    "SUPPORT": ("Organizer support may cover only part of the reference window. Use the instructions for proof at each station.", "https://rusa.org/pages/rulesForRiders"),
    "CARD": ("Include event details, place, address, mileage and timed checkpoint windows. Arrange staffing at start and secure timed proof at finish.", "https://rusa.org/pages/orgreg"),
}


def rule_keys(s):
    if s.role == "start":
        return "START CARD SUPPORT"
    if s.role == "finish":
        return "FINISH BANDS CARD SUPPORT"
    return "PACE KM BANDS SUPPORT" + (" EARLY" if s.clock_km < 60 else "")


def local(time, z):
    return time.astimezone(z).isoformat(sep=" ", timespec="minutes")


def elapsed(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes(start, end):
    return (end - start) // timedelta(minutes=1)


def decimal_text(km):
    return format(km.normalize(), "f")


def span(start, end, z):
    return f"{local(start, z)} to {local(end, z)}"


def event_line(event, stations):
    return f"{event.name} | ACP {event.nominal} km | route {decimal_text(stations[-1].km)} km"


def station_lines(station):
    s = station
    return [
        f"{s.id}   {s.name}   |   {ROLES[s.role]}",
        f"{s.raw} {s.unit} cumulative | {s.address}",
        f"Local zone   {s.zone}",
        f"Opens        {local(s.begin, s.zone)}   (+{elapsed(s.open_min)})",
        f"Closes       {local(s.end, s.zone)}   (+{elapsed(s.close_min)})",
        f"Proof        {s.proof}",
    ]


def paper(lines):
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, width=90, subsequent_indent="             ",
                                     replace_whitespace=False, break_on_hyphens=False) or [""])
    return "\n".join(wrapped) + "\n"


def rider(event, stations):
    pages = []
    for pos in range(0, len(stations), 2):
        lines = ["BREVET WINDOW  /  RIDER CONTROL CARD", event_line(event, stations),
                 f"Official start   {local(event.start, event.zone)} ({event.zone})",
                 f"Card {pos // 2 + 1} of {(len(stations) + 1) // 2}   Rider ____________________   RUSA # __________",
                 "Visit controls in order. Intermediate times guide pacing. Follow the listed proof instructions.", ""]
        for s in stations[pos:pos + 2]:
            lines.extend(station_lines(s))
            if s.role == "control" and s.close_min > stations[-1].close_min:
                lines.append("Advisory closing extends past the official event finish: " + local(stations[-1].end, s.zone))
            for shift in s.shifts:
                lines.append(f"Support      {span(shift.begin, shift.end, s.zone)} | {shift.service}")
            if not s.shifts:
                lines.append("Support      No staffed service listed.")
            lines.extend(["Passage date/time ____________________  Stamp / initials ____________________", ""])
        if pos + 2 >= len(stations):
            lines.append("Rider signature at finish ____________________________________")
        pages.append(paper(lines))
    return "\f".join(pages)


def duty(event, stations, selected=None):
    pages = []
    for s in stations:
        if selected is not None and s.id != selected:
            continue
        intervals = list(coverage(s))
        gap = sum(minutes(a, b) for kind, a, b in intervals if kind == "gap")
        lines = ["BREVET WINDOW  /  STATION DUTY SHEET", event_line(event, stations),
                 f"Official start   {local(event.start, event.zone)} ({event.zone})", ""]
        lines.extend(station_lines(s))
        lines.extend(["", "STAFF ROSTER  /  Full scheduled shifts"])
        for sh in s.shifts:
            lines.append(f"{span(sh.begin, sh.end, s.zone)}  {sh.lead} | {sh.service}")
        if not s.shifts:
            lines.append("No staffed shift scheduled.")
        lines.extend(["", f"WINDOW COVERAGE  /  {s.close_min - s.open_min - gap} min staffed, {gap} min uncovered"])
        for kind, a, b in intervals:
            lines.append(f"{kind.upper():7}  {span(a, b, s.zone)}  ({minutes(a, b)} min)")
        if s.role == "start" and gap:
            lines.append("Start staffing required. Assign staff for each uncovered interval before distributing.")
        if s.role == "control" and s.close_min > stations[-1].close_min:
            lines.append("This pacing window extends beyond the event finish deadline.")
        lines.extend(["", "Handover / notes ______________________________________________________",
                      f"Rule references   {rule_keys(s)}   (see rules.csv)"])
        pages.append(paper(lines))
    return "\f".join(pages)


def csv_text(headers, data):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(headers.split())
    for row in data:
        writer.writerow(["'" + x if isinstance(x, str) and x.startswith(("=", "+", "-", "@")) else x for x in row])
    return stream.getvalue()


def staff_conflicts(stations):
    """Find a named lead scheduled at distinct stations at overlapping UTC times."""
    by_lead = {}
    for station in stations:
        for shift in station.shifts:
            schedule = by_lead.setdefault(shift.lead, {}).setdefault(station.id, [])
            schedule.append((shift.begin, shift.end))
    for lead, site_schedules in sorted(by_lead.items()):
        assignments = []
        for station, schedule in site_schedules.items():
            merged = []
            for start, end in sorted(schedule):
                if merged and start <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                else:
                    merged.append((start, end))
            assignments.extend((a, b, station) for a, b in merged)
        active = []
        for start, end, station in sorted(assignments):
            active = [item for item in active if item[1] > start]
            for _, prior_end, prior_station in active:
                until = min(end, prior_end)
                first, second = sorted((station, prior_station))
                yield (lead, first, second, start.isoformat(), until.isoformat(), minutes(start, until))
            active.append((start, end, station))


def exports(event, stations):
    controls, roster, intervals = [], [], []
    for s in stations:
        common = (s.id, s.name, s.zone.key)
        controls.append((event.name, event.nominal, decimal_text(stations[-1].km), *common,
                         s.role, ROLES[s.role], s.raw, s.unit, decimal_text(s.km), s.clock_km,
                         s.address, s.proof, local(s.begin, s.zone), local(s.end, s.zone),
                         s.open_min, s.close_min, rule_keys(s), local(stations[-1].end, s.zone),
                         s.role == "control" and s.close_min > stations[-1].close_min))
        for sh in s.shifts:
            roster.append((*common, sh.lead, sh.service, local(sh.begin, s.zone), local(sh.end, s.zone),
                           minutes(sh.begin, sh.end), max(0, minutes(max(s.begin, sh.begin), min(s.end, sh.end)))))
        for kind, a, b in coverage(s):
            intervals.append((*common, kind, local(a, s.zone), local(b, s.zone), minutes(a, b)))
    return {
        "staff-conflicts.csv": csv_text("lead station_a station_b start_utc end_utc overlap_minutes", staff_conflicts(stations)),
        "rider-card.txt": rider(event, stations),
        "station-sheets.txt": duty(event, stations),
        "controls.csv": csv_text("event nominal_km actual_total_km station name timezone role timing raw_distance unit actual_km timing_km address proof opens closes opens_elapsed_min closes_elapsed_min rules official_finish pacing_past_finish", controls),
        "duty.csv": csv_text("station name timezone lead service shift_from shift_until shift_min inside_window_min", roster),
        "coverage.csv": csv_text("station name timezone status interval_from interval_until minutes", intervals),
        "rules.csv": csv_text("rule_id meaning source_url", ((key, *value) for key, value in RULES.items())),
    }


def write_zip(destination, files):
    target = Path(destination)
    if not target.parent.is_dir():
        raise ValueError(f"{target.parent}: output directory does not exist")
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as fp:
        staged = Path(fp.name)
    try:
        with ZipFile(staged, "w") as archive:
            for name, content in files.items():
                member = ZipInfo(name)
                member.external_attr = 0o100644 << 16
                archive.writestr(member, content.encode("utf-8"), compress_type=ZIP_DEFLATED)
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
