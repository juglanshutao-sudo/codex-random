#!/usr/bin/env python3
"""Publish only the occupied half-open intervals of an explicit-event calendar."""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
STAMP = "%Y%m%dT%H%M%SZ"
EVENT_FIELDS = {"UID", "DTSTAMP", "DTSTART", "DTEND", "DURATION", "STATUS", "TRANSP"}
PRIVATE = {"SUMMARY", "DESCRIPTION", "LOCATION", "ORGANIZER", "ATTENDEE", "URL",
           "CLASS", "CATEGORIES", "CONTACT", "COMMENT", "CREATED", "LAST-MODIFIED",
           "SEQUENCE", "PRIORITY", "GEO", "ATTACH", "RESOURCES"}
NAME = r"[A-Za-z0-9-]+"
CONTENT = re.compile(rf'({NAME})((?:;{NAME}=(?:"[^"]*"|[^:;"]+))*)\:(.*)')
PARAM = re.compile(rf';({NAME})=("[^"]*"|[^:;"]+)')


class CalendarError(ValueError):
    """A sanitized failure that may be shown without disclosing input data."""


def utc_stamp(s):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", s):
        raise CalendarError("expected UTC basic timestamp YYYYMMDDThhmmssZ")
    try:
        return datetime.strptime(s, STAMP).replace(tzinfo=UTC)
    except ValueError:
        raise CalendarError("invalid UTC timestamp") from None


def zone(name):
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        raise CalendarError("time zone absent from system database") from None


def local_instant(dt, tz):
    choices = set()
    for fold in (0, 1):
        u = dt.replace(tzinfo=tz, fold=fold).astimezone(UTC)
        if u.astimezone(tz).replace(tzinfo=None) == dt:
            choices.add(u)
    if len(choices) != 1:
        raise CalendarError("ambiguous or nonexistent local time; supply UTC instances")
    return choices.pop()


def time_value(field, date_zone):
    params, value = field
    if set(params) - {"VALUE", "TZID"}:
        raise CalendarError("unsupported time parameter")
    kind = params.get("VALUE", "DATE-TIME").upper()
    if kind == "DATE":
        if not date_zone or "TZID" in params or not re.fullmatch(r"[0-9]{8}", value):
            raise CalendarError("all-day dates require --date-zone and a DATE value")
        try:
            midnight = datetime.strptime(value, "%Y%m%d")
        except ValueError:
            raise CalendarError("invalid date") from None
        return local_instant(midnight, date_zone), midnight
    if kind != "DATE-TIME":
        raise CalendarError("unsupported time value type")
    if "TZID" not in params:
        return utc_stamp(value), None
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}", value):
        raise CalendarError("TZID requires local date-time")
    try:
        local = datetime.strptime(value, "%Y%m%dT%H%M%S")
    except ValueError:
        raise CalendarError("invalid local time") from None
    return local_instant(local, zone(params["TZID"])), None


def duration_end(field, start_field, start, day, date_zone):
    params, value = field
    match = re.fullmatch(
        r"\+?P(?:(?P<weeks>[0-9]+)W|(?:(?P<days>[0-9]+)D)?"
        r"(?:T(?:(?P<hours>[0-9]+)H)?(?:(?P<minutes>[0-9]+)M)?(?:(?P<seconds>[0-9]+)S)?)?)",
        value.upper(),
    )
    if params or not match or value.upper().endswith("T"):
        raise CalendarError("invalid event duration")
    # Longer components than this cannot fit Python's year 1..9999 horizon
    # except with leading zeroes. Reject safely before int conversion.
    parts = {}
    for key, digits in match.groupdict().items():
        digits = (digits or "").lstrip("0")
        if len(digits) > 12:
            raise CalendarError("duration exceeds supported range")
        parts[key] = int(digits or "0")
    if not any(parts.values()):
        raise CalendarError("duration must be positive")
    if day is not None and "T" in value.upper():
        raise CalendarError("DATE events require nominal day or week duration")
    days = parts["weeks"] * 7 + parts["days"]
    if days:
        tz = UTC
        if day is not None:
            tz = date_zone
        elif "TZID" in start_field[0]:
            tz = zone(start_field[0]["TZID"])
        local = start.astimezone(tz).replace(tzinfo=None)
        start = local_instant(local + timedelta(days=days), tz)
    # RFC 5545 adds nominal days before exact elapsed hours/minutes/seconds.
    return start + timedelta(hours=parts["hours"], minutes=parts["minutes"], seconds=parts["seconds"])


def event_interval(event, seen, date_zone):
    if not {"UID", "DTSTAMP", "DTSTART"} <= event.keys():
        raise CalendarError("event lacks identity, revision stamp, or start")
    for key in ("UID", "DTSTAMP", "STATUS", "TRANSP"):
        if key in event and event[key][0]:
            raise CalendarError("unsupported identity/status parameter")
    ident = event["UID"][1]
    if not ident or ident in seen:
        raise CalendarError("missing or repeated event identity; export resolved instances")
    seen.add(ident)
    utc_stamp(event["DTSTAMP"][1])
    status = event.get("STATUS", ({}, "CONFIRMED"))[1].upper()
    trans = event.get("TRANSP", ({}, "OPAQUE"))[1].upper()
    if status not in {"CONFIRMED", "TENTATIVE", "CANCELLED"} or trans not in {"TRANSPARENT", "OPAQUE"}:
        raise CalendarError("unknown status or transparency")
    start, day = time_value(event["DTSTART"], date_zone)
    if "DTEND" in event and "DURATION" in event:
        raise CalendarError("event cannot have both end and duration")
    if "DURATION" in event:
        end = duration_end(event["DURATION"], event["DTSTART"], start, day, date_zone)
    elif "DTEND" in event:
        end, end_day = time_value(event["DTEND"], date_zone)
        if (end_day is None) != (day is None) or end <= start:
            raise CalendarError("invalid event range or mismatched types")
    elif day is not None:
        end = local_instant(day + timedelta(days=1), date_zone)
    else:
        end = start
    if trans != "TRANSPARENT" and status != "CANCELLED" and end > start:
        return start, end


def intervals(data, date_zone=None):
    # Unfold before decoding: a physical fold may split a UTF-8 code point.
    raw = data.replace(b"\r\n", b"\n")
    if b"\r" in raw:
        raise CalendarError("bare carriage return")
    try:
        lines = re.sub(rb"\n[ \t]", b"", raw).decode("utf-8").split("\n")
    except UnicodeDecodeError:
        raise CalendarError("invalid UTF-8") from None
    if lines and lines[-1] == "":
        lines.pop()
    scope = "initial"
    event, seen, header, result = {}, set(), {}, []
    for number, line in enumerate(lines, 1):
        try:
            m = CONTENT.fullmatch(line)
            if not m or any(ord(c) < 32 and c != "\t" for c in line):
                raise CalendarError("invalid content line")
            key, raw_params, value = m.groups()
            key = key.upper()
            params = {}
            for name, val in PARAM.findall(raw_params):
                if name.upper() in params:
                    raise CalendarError("duplicate property parameter")
                params[name.upper()] = val.strip('"')
            if key in {"BEGIN", "END"}:
                if params:
                    raise CalendarError("unexpected component parameters")
                edge = scope, key, value.upper()
                if edge == ("initial", "BEGIN", "VCALENDAR"):
                    scope = "calendar"
                elif edge == ("calendar", "BEGIN", "VEVENT"):
                    scope, event = "event", {}
                elif edge == ("event", "END", "VEVENT"):
                    span = event_interval(event, seen, date_zone)
                    if span:
                        result.append(span)
                    scope = "calendar"
                elif edge == ("calendar", "END", "VCALENDAR"):
                    scope = "closed"
                else:
                    raise CalendarError("unexpected component or nesting")
            elif scope == "event" and key in EVENT_FIELDS:
                if key in event:
                    raise CalendarError("duplicate event property")
                event[key] = params, value
            elif scope == "event" and key in PRIVATE:
                continue
            elif scope == "calendar" and key in {"PRODID", "VERSION", "CALSCALE"}:
                if params or key in header:
                    raise CalendarError("invalid calendar header")
                header[key] = value
            else:
                raise CalendarError("unsupported property or component scope")
        except (CalendarError, OverflowError) as exc:
            message = str(exc) if isinstance(exc, CalendarError) else "time outside supported range"
            raise CalendarError(f"line {number}: {message}") from None
    if scope != "closed" or not header.get("PRODID") or header.get("VERSION") != "2.0" or header.get("CALSCALE","GREGORIAN").upper() != "GREGORIAN":
        raise CalendarError("invalid or incomplete calendar envelope")
    return result


def clip_union(spans, lo, hi, grid_minutes=None):
    if lo >= hi:
        raise CalendarError("publication window must be nonempty")
    merged = []
    for a, b in sorted(spans):
        a, b = max(a, lo), min(b, hi)
        if a >= b:
            continue
        if grid_minutes:
            # UTC day-aligned grid. Clip before rounding to ignore events entirely
            # outside the release window. Saturate both ends to avoid overflow.
            width = 60 * grid_minutes
            a_s = (a.hour * 60 + a.minute) * 60 + a.second
            b_s = (b.hour * 60 + b.minute) * 60 + b.second
            a -= min(a - lo, timedelta(seconds=a_s % width))
            b += min(hi - b, timedelta(seconds=(-b_s) % width))
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def fmt(dt):
    return f"{dt.year:04d}{dt.month:02d}{dt.day:02d}T{dt.hour:02d}{dt.minute:02d}{dt.second:02d}Z"


def render(merged, lo, hi):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Busy Veil//EN",
             "BEGIN:VFREEBUSY", f"UID:{uuid.uuid4()}@busy-veil.invalid",
             "DTSTAMP:"+fmt(datetime.now(UTC)), "DTSTART:"+fmt(lo), "DTEND:"+fmt(hi)]
    lines += ["FREEBUSY:"+fmt(a)+"/"+fmt(b) for a, b in merged]
    return ("\r\n".join(lines + ["END:VFREEBUSY","END:VCALENDAR",""])).encode("ascii")


def publish(source, output, lo, hi, date_zone=None, grid_minutes=None):
    if output.exists() and source.samefile(output):
        raise CalendarError("input and output must differ")
    with source.open("rb") as source_file:
        data = source_file.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise CalendarError("input exceeds 16 MiB limit")
    merged = clip_union(intervals(data, date_zone), lo, hi, grid_minutes)
    content = render(merged, lo, hi)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(content)
        os.replace(tmp, output)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return len(merged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--from", dest="start", required=True, metavar="UTC")
    parser.add_argument("--until", required=True, metavar="UTC")
    parser.add_argument("--date-zone", help="IANA zone for all-day dates")
    parser.add_argument("--grid-minutes", type=int, choices=(5, 10, 15, 30, 60),
                        help="round occupied time outward on a UTC grid within the window")
    args = parser.parse_args()
    try:
        count = publish(args.source, args.output, utc_stamp(args.start), utc_stamp(args.until),
                        zone(args.date_zone) if args.date_zone else None, args.grid_minutes)
    except CalendarError as e:
        parser.exit(2, f"Calendar rejected: {e}\n")
    except OSError:
        parser.exit(2, "I/O failure: check local input and destination permissions.\n")
    print(f"Published {count} merged busy interval(s).")


if __name__ == "__main__":
    main()
