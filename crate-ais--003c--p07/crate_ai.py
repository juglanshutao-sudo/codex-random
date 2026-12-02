"""Inspect the payload received from a GS1 scanner."""
import string

GS = chr(29)
SPECS = {
    "00": ("SSCC", 18, "key"), "01": ("GTIN", 14, "key"),
    "02": ("CONTENT", 14, "key"), "10": ("BATCH/LOT", 20, "text"),
    "11": ("PROD DATE", 6, "date"), "13": ("PACK DATE", 6, "date"),
    "15": ("BEST BEFORE", 6, "date"), "16": ("SELL BY", 6, "date"),
    "17": ("USE BY", 6, "date"), "21": ("SERIAL", 20, "text"),
    "30": ("VAR. COUNT", 8, "count"), "37": ("COUNT", 8, "count"),
}
CSET82 = set(string.ascii_letters + string.digits + "!\"%&'()*+,-./:;<=>?_")


def check_digit(body):
    total = sum(int(digit) * (3 if index % 2 == 0 else 1)
                for index, digit in enumerate(reversed(body)))
    return str(-total % 10)


def fixed(ai):
    return SPECS[ai][2] in ("key", "date")


class ScanError(ValueError):
    def __init__(self, code, start, end, message):
        super().__init__(message)
        self.detail = dict(code=code, span=[start, end], message=message)


def interpret(ai, value, offsets, reference_year):
    """offsets maps decoded character boundaries to positions in the original scan."""
    import calendar
    name, limit, kind = SPECS[ai]
    if not value or (fixed(ai) and len(value) < limit):
        raise ScanError("short_value", offsets[-1], offsets[-1], f"{name} value incomplete")
    if len(value) > limit:
        raise ScanError("long_value", offsets[limit], offsets[-1],
                        f"{name} exceeds {limit} characters; check separator")
    allowed = CSET82 if kind == "text" else string.digits
    for i, ch in enumerate(value):
        if ch not in allowed:
            raise ScanError("character", offsets[i], offsets[i+1], f"Invalid {name} character")
    if kind == "key":
        expected = check_digit(value[:-1])
        if expected != value[-1]:
            raise ScanError("check_digit", offsets[-2], offsets[-1], f"{name} check digit should be {expected}")
    if kind == "date":
        year = reference_year - 49 + (int(value[:2]) - (reference_year - 49)) % 100
        month, day = int(value[2:4]), int(value[4:])
        if not 1 <= month <= 12:
            raise ScanError("month", offsets[2], offsets[4], "Month must be 01–12")
        last = calendar.monthrange(year, month)[1]
        if day > last:
            raise ScanError("day", offsets[4], offsets[6], f"Month has {last} days")
        return {"date": f"{year:04}-{month:02}-{day or last:02}",
                "precision": "day" if day else "month"}
    if kind == "count":
        return int(value)
    return value


def read_bracketed(source, pos):
    if source[pos] != "(":
        raise ScanError("marker", pos, pos + 1, "Expected an opening AI parenthesis")
    end = source.find(")", pos + 1)
    if end == -1:
        raise ScanError("marker", pos, len(source), "Unclosed AI marker")
    ai = source[pos+1:end]
    if ai not in SPECS:
        raise ScanError("unknown_ai", pos+1, end, "Unsupported AI")
    start = end + 1
    cursor = start
    offsets, chars = [start], []
    while cursor < len(source) and source[cursor] != "(":
        if source[cursor] == "\\":
            if source[cursor+1:cursor+2] not in ("(", ")"):
                raise ScanError("escape", cursor, min(len(source), cursor+2), "Expected escaped parenthesis")
            cursor += 1
        chars.append(source[cursor])
        cursor += 1
        offsets.append(cursor)
    return ai, (pos + 1, end), "".join(chars), offsets


def read_raw(source, pos):
    ai = source[pos:pos+2]
    if ai not in SPECS:
        raise ScanError("unknown_ai", pos, min(pos+2, len(source)), "Unsupported or truncated AI prefix")
    start = pos + 2
    end = min(start + SPECS[ai][1], len(source)) if fixed(ai) else len(source)
    gs_at = source.find(GS, start, end)
    if gs_at != -1:
        end = gs_at
    return ai, (pos, start), source[start:end], range(start, end + 1)


def parse(source, reference_year, required=()):
    bracketed = source.startswith("(")
    prefix = ""
    if source.startswith("]"):
        prefix = source[:3]
        if prefix not in ("]C1", "]d2", "]Q3"):
            raise ScanError("symbology", 0, len(prefix), "Unsupported AIM identifier")
    pos = len(prefix)
    if pos == len(source):
        raise ScanError("empty", pos, pos, "No element string")
    fields, warnings = [], []
    while pos < len(source):
        if source[pos] == GS:
            raise ScanError("unexpected_gs", pos, pos+1, "Unexpected group separator")
        ai, ai_span, value, offsets = (read_bracketed if bracketed else read_raw)(source, pos)
        end = offsets[-1]
        fields.append(dict(ai=ai, title=SPECS[ai][0], value=value,
                           interpreted=interpret(ai, value, offsets, reference_year),
                           ai_span=list(ai_span), value_span=[offsets[0], end], span=[pos, end]))
        pos = end
        if not bracketed and pos < len(source) and source[pos] == GS:
            if fixed(ai) or pos + 1 == len(source):
                warnings.append(dict(code="redundant_gs", span=[pos, pos+1]))
            pos += 1
    missing = sorted(set(required) - {f["ai"] for f in fields})
    if missing:
        raise ScanError("missing_ai", len(source), len(source), "Expected AI(s) absent: " + ", ".join(missing))
    hri, scan = [], []
    for i, f in enumerate(fields):
        ai, val = f["ai"], f["value"]
        hri.append("(" + ai + ")" + val.replace("(", "\\(").replace(")", "\\)"))
        scan.append(ai + val)
        if not fixed(ai) and i + 1 < len(fields):
            scan.append(GS)
    return dict(format="bracketed" if bracketed else "scan", aim=prefix,
                reference_year=reference_year, fields=fields, warnings=warnings,
                bracketed="".join(hri), scan=prefix + "".join(scan))


def main():
    import argparse
    import datetime
    import json
    import sys
    cli = argparse.ArgumentParser(description="Inspect a single GS1 scan, or transcode its element strings.")
    cli.add_argument("command", choices=["inspect", "encode", "bracket"],
                     help="JSON report, normalized scan bytes, or escaped bracketed form")
    cli.add_argument("input", nargs="?", help="source text; omit to read one UTF-8 record on stdin")
    cli.add_argument("--year", type=int, default=datetime.date.today().year,
                     help="reference year for the GS1 rolling 100-year window")
    cli.add_argument("--require", default="", help="comma-separated expected AIs in this record")
    args = cli.parse_args()
    if not 50 <= args.year <= 9949:
        cli.error("--year must be between 50 and 9949")
    required = args.require.split(",") if args.require else []
    if any(ai not in SPECS for ai in required):
        cli.error("unsupported AI in --require")
    source = args.input
    try:
        if source is None:
            data = sys.stdin.buffer.read()
            if data.endswith(b"\r\n"):
                data = data[:-2]
            elif data.endswith(b"\n"):
                data = data[:-1]
            source = data.decode("utf-8")
        result = parse(source, args.year, required)
    except UnicodeDecodeError as exc:
        print(json.dumps({"error": {"code": "utf8", "byte_span": [exc.start, exc.end]}}), file=sys.stderr)
        return 2
    except ScanError as exc:
        print(json.dumps({"error": exc.detail}, ensure_ascii=True), file=sys.stderr)
        return 2
    if args.command == "inspect":
        print(json.dumps(result, indent=2))
    elif args.command == "encode":
        sys.stdout.buffer.write(result["scan"].encode("ascii"))
    else:
        print(result["bracketed"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
