"""Reader for the scientific fields of a local Extended photometry report."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext
from fractions import Fraction as F
import re


def number(value, name):
    if not re.fullmatch(r"[+-]?(?:\d{1,18}(?:\.\d{0,18})?|\.\d{1,18})", value):
        raise ValueError(f"invalid {name}: {value!r} (expected plain decimal)")
    return F(value)


def fmt(value, places=15):
    with localcontext() as ctx:
        ctx.prec = 64
        result = Decimal(value.numerator) / Decimal(value.denominator)
        s = f"{result:.{places}f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def excel_time(value):
    """AAVSO US month/day/year, UT, optional seconds; dotted AM/PM accepted."""
    raw = re.sub(r"\b([AP])\.M\.?$", r"\1M", value.strip().upper())
    fraction = F(0)
    match = re.search(r"(:\d{1,2})(\.\d{1,18})(?= [AP]M$)", raw)
    if match and raw[:match.start()].count(":") == 1:
        fraction = F(match.group(2))
        raw = raw[:match.start(2)] + raw[match.end(2):]
    for pattern in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p"):
        try:
            dt = datetime.strptime(raw, pattern)
            break
        except ValueError:
            continue
    else:
        raise ValueError(f"invalid EXCEL UT date: {value!r}; use MM/DD/YYYY hh:mm[:ss] AM/PM")
    return F(24405875,10) + (dt-datetime(1970,1,1)).days + F(dt.hour*3600+dt.minute*60+dt.second,86400) + fraction / 86400


def delimiter(value):
    aliases = {"comma": ",", "tab": "\t"}
    if value.lower() in aliases:
        return aliases[value.lower()]
    if value.isascii() and value.isdigit() and len(value) > 1 and int(value) in range(33,127):
        value = chr(int(value))
    if len(value) != 1 or not 33 <= ord(value) <= 126 or value in "|#":
        raise ValueError(f"unsupported DELIM={value!r}")
    return value


@dataclass(frozen=True)
class Reading:
    line: int
    raw_date: str
    date_type: str
    time: F
    band: str
    magnitude: F
    error: object
    limit: bool
    observer: str
    transform: str
    mtype: str


def read_report(payload, target, bands, basis):
    rows = []
    found = set()
    meta = {}
    sep = None
    started = False
    for line, raw in enumerate(payload.decode("utf-8-sig").splitlines(), 1):
        raw = raw.strip()
        if not raw:
            continue
        try:
            if raw.startswith("#"):
                key, yes, value = raw[1:].strip().partition("=")
                key = key.strip().upper()
                if not yes or key not in {"TYPE","DATE","DELIM","OBSCODE"}:
                    continue
                value = value.strip()
                if started and key in {"TYPE","DELIM"}:
                    raise ValueError(f"{key} may only be set before data")
                if key == "TYPE" and value.upper() != "EXTENDED":
                    raise ValueError("only TYPE=Extended is accepted")
                if key == "DELIM":
                    sep = delimiter(value)
                if key == "DATE" and value.upper() not in {"JD","HJD","EXCEL"}:
                    raise ValueError(f"unsupported DATE={value!r}")
                meta[key] = value
                continue
            started = True
            if not {"TYPE","DELIM","DATE"} <= meta.keys():
                raise ValueError("missing TYPE, DELIM, or DATE declaration")
            fields = [f.strip() for f in raw.split(sep)]
            if len(fields) != 15:
                raise ValueError(f"expected 15 Extended fields, got {len(fields)}")
            star, when, mag, err, band, trans, mtype = fields[:7]
            if star.casefold() != target.casefold():
                continue
            band = band.upper()
            if not re.fullmatch(r"[A-Z0-9_-]{1,12}", band):
                raise ValueError(f"invalid filter code {band!r}")
            found.add(band)
            if bands and band not in bands:
                continue
            date_type = meta["DATE"].upper()
            if ("JD" if date_type=="EXCEL" else date_type) != basis:
                raise ValueError(f"DATE={date_type} incompatible with ephemeris basis {basis}")
            if mtype.upper() not in {"STD","ABS"}:
                raise ValueError(f"MTYPE={mtype!r}; this tool needs calibrated STD/ABS magnitudes")
            t = excel_time(when) if date_type == "EXCEL" else number(when, "time")
            limit = mag.startswith("<")
            m = number(mag[1:] if limit else mag, "magnitude")
            error = None if err.lower() == "na" else number(err, "magnitude error")
            if error is not None and error < 0:
                raise ValueError("negative magnitude uncertainty")
            rows.append(Reading(line,when,date_type,t,band,m,error,limit,meta.get("OBSCODE",""),trans,mtype))
        except ValueError as ex:
            raise ValueError(f"line {line}: {ex}") from ex
    if not found:
        raise ValueError(f"target {target!r} has no observations")
    if bands and not (set(bands) & found):
        raise ValueError(f"no selected filters found; available: {', '.join(sorted(found))}")
    return rows, (bands or sorted(found))
