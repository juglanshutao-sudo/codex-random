"""Calendar Fold's interchange profile. Each row/event is one resolved instance."""
import csv
from datetime import UTC, datetime
import io
import re

from roster import InputError


PROPERTIES = {
    "uid": "UID", "title": "SUMMARY", "resource": "X-FOLD-RESOURCE",
    "zone": "X-FOLD-ZONE", "requested": "X-FOLD-REQUESTED", "actual": "X-FOLD-ACTUAL",
    "policy": "X-FOLD-POLICY", "start_utc": "DTSTART", "end_utc": "DTEND",
}
INVERSE = {v: k for k, v in PROPERTIES.items()}
HEADER = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Calendar Fold//Weekly Roster//EN"]


def stamp(dt):
    return dt.isoformat(timespec="seconds").replace("+00:00", "Z")


def records(rows):
    result = {}
    for row in rows:
        resolved = row.resolution
        if resolved.start is None:
            continue
        result[row.uid] = {
            "uid": row.uid, "title": row.rule.title, "resource": row.rule.resource,
            "zone": row.rule.zone, "requested": row.wall.isoformat(timespec="minutes"),
            "actual": resolved.adjusted.isoformat(timespec="seconds"), "policy": resolved.state,
            "start_utc": stamp(resolved.start), "end_utc": stamp(row.end),
        }
    return result


def csv_cell(value):
    # Neutralize spreadsheet formula prefixes without losing the original string on readback.
    return "'" + value if value.startswith(("'", "=", "+", "-", "@")) else value


def escape(value):
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def unescape(value):
    if re.search(r"\\(?:[^\\;,]|$)", re.sub(r"\\\\", "", value)):
        raise InputError("Unsupported text escape in ICS")
    return re.sub(r"\\([\\;,])", r"\1", value)


def folded(line):
    chunks, chunk, length = [], [], 0
    for ch in line:
        size = len(ch.encode("utf-8"))
        if length + size > 75:
            chunks.append("".join(chunk))
            chunk, length = [" "], 1
        chunk.append(ch)
        length += size
    return chunks + ["".join(chunk)]


def encode(rows, fmt):
    if fmt == "csv":
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(PROPERTIES)
        for row in rows.values():
            writer.writerow(csv_cell(row[key]) for key in PROPERTIES)
        return output.getvalue()
    lines = HEADER.copy()
    now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    for row in rows.values():
        lines.extend(["BEGIN:VEVENT", "DTSTAMP:" + now])
        for key, prop in PROPERTIES.items():
            value = row[key]
            if key in ("start_utc", "end_utc"):
                value = value.replace("-", "").replace(":", "")
            lines.extend(folded(prop + ":" + escape(value)))
        lines.append("END:VEVENT")
    return "\r\n".join(lines + ["END:VCALENDAR", ""])


def store_row(result, row):
    if set(row) != set(PROPERTIES) or not all(row.values()):
        raise InputError("Instance has incomplete fields")
    if row["uid"] in result:
        raise InputError(f"Repeated instance UID: {row['uid']}")
    result[row["uid"]] = row


def read_csv(body):
    result = {}
    reader = csv.reader(io.StringIO(body, newline=""), strict=True)
    try:
        if next(reader, []) != list(PROPERTIES):
            raise InputError("CSV header does not match the Calendar Fold instance profile")
        for cells in reader:
            if len(cells) != len(PROPERTIES):
                raise InputError(f"CSV row {reader.line_num}: wrong field count")
            values = [cell.removeprefix("'") for cell in cells]
            if [csv_cell(value) for value in values] != cells:
                raise InputError(f"CSV row {reader.line_num}: noncanonical text escaping")
            store_row(result, dict(zip(PROPERTIES, values)))
    except csv.Error as exc:
        raise InputError(f"Invalid CSV at line {reader.line_num}: {exc}") from exc
    return result


def read_ics(body):
    lines = []
    for line in body.replace("\r\n", "\n").removesuffix("\n").split("\n"):
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    if lines[:3] != HEADER or lines[-1:] != ["END:VCALENDAR"]:
        raise InputError("Expected a complete Calendar Fold VCALENDAR")
    result, row, stamped = {}, None, False
    for line in lines[3:-1]:
        if line == "BEGIN:VEVENT" and row is None:
            row, stamped = {}, False
        elif line == "END:VEVENT" and row is not None and stamped:
            store_row(result, row)
            row = None
        elif row is not None:
            prop, _, value = line.partition(":")
            if prop == "DTSTAMP" and not stamped:
                read_utc(value)
                stamped = True
                continue
            key = INVERSE.get(prop)
            if key is None or key in row:
                raise InputError(f"Unexpected or duplicate ICS property: {prop}")
            row[key] = read_utc(value) if key in ("start_utc", "end_utc") else unescape(value)
        else:
            raise InputError("Unexpected ICS content outside VEVENT")
    if row is not None:
        raise InputError("Unclosed VEVENT")
    return result


def read_utc(value):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", value):
        raise InputError(f"Expected ICS UTC timestamp: {value!r}")
    return stamp(datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC))


def decode(body, fmt):
    return read_csv(body) if fmt == "csv" else read_ics(body)


def differences(expected, actual):
    errors = []
    for uid in sorted(expected.keys() | actual.keys()):
        if uid not in actual:
            errors.append(f"Missing {uid}")
        elif uid not in expected:
            errors.append(f"Unexpected {uid}")
        else:
            for key in PROPERTIES:
                if expected[uid][key] != actual[uid][key]:
                    errors.append(f"{uid} {key}: expected {expected[uid][key]!r}, got {actual[uid][key]!r}")
    return errors
