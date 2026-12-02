"""RINEX 3 OBS epoch framing and native-scale 100 ns timestamps."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from datetime import date
import gzip
import hashlib
from pathlib import Path
import re

TICKS = 10_000_000
DAY = 86400
SCALE = {"G": "GPS", "R": "GLO", "E": "GAL", "C": "BDT", "J": "QZS", "I": "IRN"}
# Effective midnights of one-second increases in TAI-UTC, IERS Bulletin C 72.
LEAPS = tuple(date.fromisoformat(s).toordinal() for s in """
1972-07-01 1973-01-01 1974-01-01 1975-01-01 1976-01-01 1977-01-01
1978-01-01 1979-01-01 1980-01-01 1981-07-01 1982-07-01 1983-07-01
1985-07-01 1988-01-01 1990-01-01 1991-01-01 1992-07-01 1993-07-01
1994-07-01 1996-01-01 1997-07-01 1999-01-01 2006-01-01 2009-01-01
2012-07-01 2015-07-01 2017-01-01""".split())
LEAP_SECONDS = tuple(day * DAY + i for i, day in enumerate(LEAPS))


class InputError(ValueError):
    pass


def seconds(value):
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,7})?", value):
        raise InputError(f"expected unsigned decimal seconds with up to 7 fractional digits: {value!r}")
    whole, _, frac = value.partition(".")
    return int(whole) * TICKS + int(frac.ljust(7, "0"))


def decimal_seconds(ticks):
    sign = "-" if ticks < 0 else ""
    whole, frac = divmod(abs(ticks), TICKS)
    return sign + (f"{whole}.{frac:07d}".rstrip("0").rstrip("."))


def moment(fields, scale):
    if len(fields) != 6:
        raise InputError("expected six date/time fields")
    year, month, day, hour, minute = map(int, fields[:5])
    ordinal = date(year, month, day).toordinal()
    sec = seconds(fields[5])
    if not 0 <= hour < 24 or not 0 <= minute < 60:
        raise InputError("invalid hour or minute")
    leaping = scale in ("GLO", "UTC")
    if leaping and not date(1972, 1, 1).toordinal() <= ordinal <= date(2027, 6, 28).toordinal():
        raise InputError("GLO/UTC date outside bundled IERS table validity")
    allow60 = leaping and hour == 23 and minute == 59 and ordinal + 1 in LEAPS
    if sec >= (61 if allow60 else 60) * TICKS:
        raise InputError("invalid second for date/time system")
    elapsed = ordinal * DAY + hour * 3600 + minute * 60
    if leaping:
        elapsed += bisect_right(LEAPS, ordinal)
    return elapsed * TICKS + sec


def iso_parse(text, scale):
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2}(?:\.\d{1,7})?)", text)
    if not match:
        raise InputError("use YYYY-MM-DDTHH:MM:SS[.fffffff] in the file time system")
    return moment(match.groups(), scale)


def iso(ticks, scale):
    if ticks is None:
        return ""
    whole, fraction = divmod(ticks, TICKS)
    leap = False
    if scale in ("GLO", "UTC"):
        before = bisect_left(LEAP_SECONDS, whole)
        leap = before < len(LEAP_SECONDS) and LEAP_SECONDS[before] == whole
        whole -= before + int(leap)
    day, sod = divmod(whole, DAY)
    hour, rem = divmod(sod, 3600)
    minute, sec = divmod(rem, 60)
    suffix = f".{fraction:07d}".rstrip("0") if fraction else ""
    return f"{date.fromordinal(day).isoformat()}T{hour:02}:{minute:02}:{sec + int(leap):02}{suffix}"


@dataclass(frozen=True, slots=True)
class Frame:
    line: int
    time: int | None
    flag: int
    count: int


@dataclass
class FileData:
    version: str
    system: str
    marker: str = ""
    scale: str = ""
    interval: int | None = None
    header_first: int | None = None
    header_last: int | None = None
    frames: list = field(default_factory=list)
    notices: list = field(default_factory=list)
    digest: str = ""


def parse(path):
    with Path(path).open("rb") as raw:
        if raw.peek(2)[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=raw) as source:
                return read_records(source)
        return read_records(raw)


def read_records(source):
    digest = hashlib.sha256()

    def lines():
        for n, raw in enumerate(source, 1):
            digest.update(raw)
            yield n, raw.decode("ascii").rstrip("\r\n")

    rows = iter(lines())
    _, first = next(rows, (0, ""))
    if first[60:80].strip() != "RINEX VERSION / TYPE" or first[20:21] != "O":
        raise InputError("line 1: expected RINEX observation file (plain text or gzip)")
    version = first[:9].strip()
    if not re.fullmatch(r"3\.\d\d", version):
        raise InputError(f"line 1: unsupported RINEX version {version!r}, expected 3.xx")
    info = FileData(version, first[40:41])
    header_times = {}
    try:
        for n, text in rows:
            label, content = text[60:80].strip(), text[:60]
            if label == "END OF HEADER":
                break
            if label == "MARKER NAME":
                info.marker = content.strip()
            elif label == "INTERVAL":
                info.interval = seconds(content.strip())
            elif label in ("TIME OF FIRST OBS", "TIME OF LAST OBS"):
                header_times[label] = content.split()
        else:
            raise InputError("missing END OF HEADER")
        first_time = header_times.get("TIME OF FIRST OBS", [])
        info.scale = first_time[6] if len(first_time) > 6 else SCALE.get(info.system, "")
        if info.scale not in {*SCALE.values(), "UTC"}:
            raise InputError("unknown time scale: supply TIME OF FIRST OBS with a system identifier")
        for label, values in header_times.items():
            if len(values) not in (6, 7) or (len(values) == 7 and values[6] != info.scale):
                raise InputError(f"inconsistent time system or fields in {label}")
            value = moment(values[:6], info.scale)
            if label == "TIME OF FIRST OBS":
                info.header_first = value
            else:
                info.header_last = value
        for n, text in rows:
            if not text.strip():
                continue
            if not text.startswith(">") or len(text) < 35:
                raise InputError("expected fixed-column RINEX 3 epoch record")
            if not re.fullmatch(r"[0-6]", text[31]) or not re.fullmatch(r" *[0-9]+", text[32:35]):
                raise InputError("invalid epoch flag or following record count")
            flag, count = int(text[31]), int(text[32:35])
            fields = text[1:29].split()
            when = moment(fields, info.scale) if fields else None
            if when is None and flag in (0, 1, 5, 6):
                raise InputError("epoch time is required for this flag")
            frame = Frame(n, when, flag, count)
            marker_seen = False
            for _ in range(count):
                n, record = next(rows, (n + 1, None))
                if record is None or record.startswith(">"):
                    raise InputError(f"incomplete payload for epoch at line {frame.line}")
                if flag in (0, 1, 6) and not re.match(r"[GRECJSI]\d\d", record):
                    raise InputError(f"invalid satellite identifier in payload of line {frame.line}")
                if flag in (3, 4) and record[60:80].strip() == "MARKER NAME":
                    new_marker = record[:60].strip()
                    if not new_marker or new_marker != info.marker:
                        raise InputError(f"marker changed from {info.marker or '(unnamed)'} to "
                                         f"{new_marker or '(unnamed)'}; split into single-station files")
                    marker_seen = True
                    if flag == 3:
                        info.notices.append(f"Line {n}: new occupation at the same marker {new_marker}.")
                if flag == 4 and record[60:80].strip() in ("INTERVAL", "TIME OF FIRST OBS", "TIME OF LAST OBS"):
                    label = record[60:80].strip()
                    info.notices.append(f"Line {n}: mid-file {label} = {record[:60].strip()}")
                    if label.startswith("TIME OF") and record[48:51].strip() not in ("", info.scale):
                        raise InputError("mid-file time-system change cannot share one grid")
            if flag == 3 and not marker_seen:
                raise InputError("flag 3 new-site occupation requires a MARKER NAME record")
            info.frames.append(frame)
    except ValueError as exc:
        raise InputError(f"line {locals().get('n', 1)}: {exc}") from exc
    info.digest = digest.hexdigest()
    return info
