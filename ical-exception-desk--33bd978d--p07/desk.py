"""Compare original recurrence identities and their actual local-calendar appointments."""
import argparse
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil.rrule import rrulestr
from dateutil.tz import datetime_exists
from icalendar import Calendar
from icalendar.parser import Contentlines

UTC = timezone.utc
LIMIT = 250000


def instant(value, zone):
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=zone)
    return datetime.combine(value, time.min, zone)


def key(value, zone):
    if isinstance(value, datetime):
        return instant(value, zone).astimezone(UTC).isoformat().replace("+00:00", "Z")
    return value.isoformat()


def fields(event, name):
    values = event.get(name, [])
    return values if isinstance(values, list) else [values]


def field_value(event, name):
    value = event.get(name)
    if value is None:
        return None
    if not hasattr(value, "dt"):
        raise ValueError(f"unsupported {name} value")
    raw = value.dt
    if not isinstance(raw, date):
        raise ValueError(f"unsupported {name} time form")
    if value.params.get("TZID") and isinstance(raw, datetime) and raw.tzinfo is None:
        raise ValueError(f"unresolved TZID on {name}")
    return raw


@dataclass(frozen=True)
class Span:
    days: int = 0
    elapsed: timedelta = timedelta()

    def end(self, start, zone):
        local = start + timedelta(days=self.days)
        if self.elapsed:
            return instant(local, zone).astimezone(UTC) + self.elapsed
        return local


DURATION_FORM = re.compile(
    r"\+?P(?:(?P<weeks>[0-9]+)W|(?:(?P<days>[0-9]+)D)?"
    r"(?:T(?:(?P<hours>[0-9]+)H)?(?:(?P<minutes>[0-9]+)M)?(?:(?P<seconds>[0-9]+)S)?)?)",
    re.IGNORECASE,
)


def duration(event, start, fallback, zone):
    end = field_value(event, "DTEND")
    if end is not None:
        if event.duration_text is not None:
            raise ValueError("DTEND and DURATION supplied together")
        if isinstance(start, datetime) != isinstance(end, datetime):
            raise ValueError("DTSTART and DTEND have different value types")
        if isinstance(start, datetime) and bool(start.tzinfo) != bool(end.tzinfo):
            raise ValueError("mixed floating and zoned endpoints")
        if isinstance(start, datetime):
            elapsed = instant(end,zone).astimezone(UTC) - instant(start,zone).astimezone(UTC)
            span = Span(elapsed=elapsed)
        else:
            span = Span(days=(end-start).days)
        if span.days < 0 or span.elapsed < timedelta():
            raise ValueError("negative event duration")
        return span
    if event.duration_text is None:
        return fallback
    match = DURATION_FORM.fullmatch(event.duration_text)
    if not match or not any(match.groups()) or event.duration_text.upper().endswith("T"):
        raise ValueError("invalid event DURATION")
    if not isinstance(start, datetime) and 'T' in event.duration_text.upper():
        raise ValueError("all-day DURATION must use days or weeks")
    units = {name: int(value or 0) for name, value in match.groupdict().items()}
    return Span(units['days'] + 7 * units['weeks'],
                timedelta(hours=units['hours'], minutes=units['minutes'], seconds=units['seconds']))


def date_list(event, name):
    for group in fields(event, name):
        for item in group.dts:
            if not isinstance(item.dt, date):
                raise ValueError(f"{name} periods are unsupported")
            if group.params.get("TZID") and isinstance(item.dt,datetime) and item.dt.tzinfo is None:
                raise ValueError(f"unresolved TZID on {name}")
            yield item.dt


def occurrences(event, until, zone):
    start = field_value(event, "DTSTART")
    if start is None:
        raise ValueError("master VEVENT lacks DTSTART")
    if "EXRULE" in event:
        raise ValueError("legacy EXRULE is unsupported")
    yield start
    yield from date_list(event,"RDATE")
    for rule in fields(event,"RRULE"):
        # Use wall-clock recurrence; offset conversion happens per occurrence.
        rule_start = start if isinstance(start,datetime) else datetime.combine(start,time.min)
        parts = rule.to_ical().decode("ascii").split(";")
        count = int(rule["COUNT"][0]) if "COUNT" in rule else None
        if count is not None and (count <= 0 or "UNTIL" in rule):
            raise ValueError("invalid COUNT or COUNT with UNTIL")
        parsed = rrulestr(";".join(p for p in parts if not p.startswith("COUNT=")), dtstart=rule_start)
        emitted = 0
        for index, wall in enumerate(parsed):
            if index >= LIMIT:
                raise ValueError(f"recurrence exceeds {LIMIT} instances before the window end")
            raw = wall if isinstance(start,datetime) else wall.date()
            when = instant(raw,zone)
            if when.astimezone(UTC) >= until:
                break
            if not datetime_exists(when):
                continue
            yield raw
            emitted += 1
            if emitted == count:
                break


def load_calendar(path):
    # Capture the literal alongside its own property, including folded lines and
    # parameters. icalendar otherwise decodes PT24H and P1D to the same timedelta.
    lines = Contentlines.from_ical(path.read_bytes())
    marker = "X-P07-RAW-DURATION"
    names = {re.split(r"[;:]", line, maxsplit=1)[0].upper() for line in lines}
    while marker in names:
        marker += "-X"
    annotated = []
    for line in lines:
        annotated.append(line)
        if re.match(r"^DURATION[;:]", line, re.IGNORECASE):
            _, _, literal = line.parts()
            annotated.append(f"{marker}:{literal}")
    cal = Calendar.from_ical("\r\n".join(annotated))
    if cal.name != "VCALENDAR":
        raise ValueError("expected VCALENDAR")
    groups = {}
    for ev in cal.walk("VEVENT"):
        if getattr(ev,"errors",[]):
            raise ValueError(f"invalid VEVENT property: {ev.errors}")
        literal = ev.pop(marker, None)
        if isinstance(literal, list):
            raise ValueError("duplicate event DURATION")
        ev.duration_text = str(literal) if literal is not None else None
        uid = str(ev.get("UID",""))
        if not uid:
            raise ValueError("VEVENT lacks UID")
        rid = ev.get("RECURRENCE-ID")
        if rid is not None and rid.params.get("RANGE"):
            raise ValueError("RECURRENCE-ID RANGE requires explicit series splitting")
        groups.setdefault(uid,[]).append(ev)
    return groups


def expand(path, first, stop, zone, wanted=frozenset()):
    if first >= stop:
        raise ValueError("window must have positive length")
    low,high = instant(first,zone).astimezone(UTC),instant(stop,zone).astimezone(UTC)
    records = {}
    horizons = {}
    for uid, original in wanted:
        # A detached event may move a future original occurrence into the window.
        stamp = datetime.fromisoformat(original) if "T" in original else date.fromisoformat(original)
        boundary = instant(stamp, zone).astimezone(UTC) + timedelta(seconds=1)
        horizons[uid] = max(horizons.get(uid, high), boundary)
    def store(uid, original, start, span, title, state, origin):
        original_dt = instant(original,zone).astimezone(UTC)
        actual = instant(start,zone).astimezone(UTC)
        local_end = span.end(start, zone)
        end = instant(local_end,zone).astimezone(UTC)
        visible = low <= original_dt < high or low <= actual < high or actual < low < end
        ident = (uid,key(original,zone))
        if visible or ident in wanted:
            records[ident]=dict(state=state,start=key(start,zone),end=key(local_end,zone),
                                title=title,source=origin)
        else:
            records.pop(ident,None)
    for uid, events in load_calendar(path).items():
        masters = [e for e in events if "RECURRENCE-ID" not in e]
        if len(masters)!=1:
            raise ValueError(f"{uid}: expected one series master")
        master = masters[0]
        initial = field_value(master,"DTSTART")
        if initial is None: raise ValueError(f"{uid}: missing DTSTART")
        base_span = duration(master, initial, Span(days=int(not isinstance(initial, datetime))), zone)
        title = str(master.get("SUMMARY",""))
        excluded = {key(x,zone) for x in date_list(master,"EXDATE")}
        for original in occurrences(master,horizons.get(uid,high),zone):
            state = "cancelled" if str(master.get("STATUS","")).upper()=="CANCELLED" else "scheduled"
            if key(original,zone) in excluded: state="excluded"
            store(uid,original,original,base_span,title,state,"EXDATE" if state=="excluded" else "master")
        handled=set()
        for override in events:
            if override is master: continue
            original = field_value(override,"RECURRENCE-ID")
            identity = key(original,zone)
            if identity in handled:
                raise ValueError(f"{uid}: duplicate exception for {identity}")
            handled.add(identity)
            cancelled = str(override.get("STATUS","")).upper()=="CANCELLED"
            start = field_value(override,"DTSTART")
            if start is None and not cancelled:
                raise ValueError(f"{uid}: moved exception has no DTSTART")
            start = original if start is None else start
            store(uid,original,start,duration(override,start,base_span,zone),str(override.get("SUMMARY",title)),
                  "cancelled" if cancelled else "scheduled","RECURRENCE-ID")
    return records


def compare(before, after, first, stop, zone, include_unchanged=False):
    left,right=(expand(path,first,stop,zone) for path in (before,after))
    identities = left.keys() | right.keys()
    # Reconcile the same identity on the opposite side even if its actual time
    # lies completely outside the local audit window.
    if missing := right.keys() - left.keys():
        left.update({k:v for k,v in expand(before, first, stop, zone, missing).items() if k in missing})
    if missing := left.keys() - right.keys():
        right.update({k:v for k,v in expand(after, first, stop, zone, missing).items() if k in missing})
    output=[]
    for uid,original in sorted(identities):
        a,b=left.get((uid,original)),right.get((uid,original))
        if not a: change="added"
        elif not b: change="removed"
        elif a["state"]!="scheduled" and b["state"]=="scheduled": change="restored"
        elif a["state"]=="scheduled" and b["state"]!="scheduled": change="withdrawn"
        elif a["state"]!=b["state"]: change="status"
        elif (a["start"],a["end"])!=(b["start"],b["end"]): change="retimed"
        elif a["title"]!=b["title"]: change="renamed"
        else: change="unchanged"
        if include_unchanged or change!="unchanged":
            output.append(dict(uid=uid,original=original,change=change,before=a,after=b))
    return output


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    parser.add_argument("--from-date",required=True,type=date.fromisoformat)
    parser.add_argument("--until",required=True,type=date.fromisoformat,help="exclusive local date")
    parser.add_argument("--zone",default="UTC",help="window and floating-event IANA time zone")
    parser.add_argument("--all",action="store_true")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    try:
        rows=compare(args.before,args.after,args.from_date,args.until,ZoneInfo(args.zone),args.all)
    except (ValueError, TypeError, OverflowError, OSError, ZoneInfoNotFoundError) as exc:
        parser.exit(2,f"calendar input: {exc}\n")
    if args.json:
        print(json.dumps(rows,ensure_ascii=False,indent=2))
    else:
        for r in rows:
            print(r["change"],r["uid"],r["original"])
            for side in ("before","after"):
                inst=r[side]
                if inst: print(f'  {side}: {inst["state"]} {inst["start"]} .. {inst["end"]} {inst["title"]} [{inst["source"]}]')
        print(f"{len(rows)} displayed")
