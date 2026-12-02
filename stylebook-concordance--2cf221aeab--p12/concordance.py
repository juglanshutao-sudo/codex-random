"""Stylebook Concordance: retain the source while comparing historical dates."""
import argparse
import csv
import json
import re
import sys

from calendar_days import Date, calendar, day_number, from_day

PROFILES = ("england", "julian", "gregorian")
STYLES = ("jan1", "lady-day", "civil", "unknown")
FIELDS = ("record", "source", "expression", "profile", "year_style")
LABEL = re.compile(r"([0-9]{4})(?:/([0-9]{1,2}|[0-9]{4}))?-([0-9]{2})-([0-9]{2})")


def endpoint(label, profile, policy):
    match = LABEL.fullmatch(label)
    if not match:
        raise ValueError(f"Invalid date {label!r}; expected YYYY-MM-DD or YYYY/Y, YYYY/YY, YYYY/YYYY followed by -MM-DD")
    raw, suffix, month, day = match.groups()
    year, month, day = int(raw), int(month), int(day)
    if not 1500 <= year <= 2099:
        raise ValueError("Supported written years are 1500–2099")
    early = (month, day) < (3, 25)
    if policy == "civil":
        if profile != "england":
            raise ValueError("civil year numbering requires the england profile")
        style = "lady-day" if year <= 1751 else "jan1"
    else:
        style = policy
    if suffix:
        if style != "lady-day" or not early or not str(year + 1).endswith(suffix):
            raise ValueError(f"Dual year {label!r} must name consecutive Lady-Day and January years before March 25")
    y = year + int(style == "lady-day" and early)
    if policy == "civil" and year == 1751 and y != year:
        raise ValueError("England's civil 1751 ended on December 31; it has no January–March 24")
    date = Date(y, month, day)
    system = calendar(date, profile)
    n = day_number(date, system)
    return {"written": label, "jan_numbered": str(date), "calendar": system, "year_start": style,
            "day_number": n, "gregorian": str(from_day(n, "gregorian")), "julian": str(from_day(n, "julian"))}


def interpret(expression, profile, year_style):
    if profile not in PROFILES or year_style not in STYLES:
        raise ValueError("Unsupported calendar profile or year style")
    pieces = expression.split("..")
    if len(pieces) not in (1, 2):
        raise ValueError("Expected one date or a closed interval with one '..'")
    # Unknown means a document convention. Apply each hypothesis consistently
    # across both endpoints, retaining the discrete alternatives.
    policies = ("jan1", "lady-day") if year_style == "unknown" else (year_style,)
    alternatives, rejected = {}, []
    for policy in policies:
        try:
            first = endpoint(pieces[0], profile, policy)
            last = endpoint(pieces[-1], profile, policy)
            key = first["day_number"], last["day_number"]
            if key[0] > key[1]:
                raise ValueError("Interval ends before it starts")
            if key not in alternatives:
                alternatives[key] = {"first": first, "last": last, "interpretations": [], "inclusive_days": key[1]-key[0]+1}
            alternatives[key]["interpretations"].append(policy)
        except ValueError as exc:
            rejected.append({"policy": policy, "reason": str(exc)})
    if not alternatives:
        raise ValueError(" | ".join(f"{r['policy']}: {r['reason']}" for r in rejected))
    return {"alternatives": list(alternatives.values()), "rejected": rejected}


def audit(row):
    result = dict(row)
    if not all(isinstance(row.get(k), str) and row[k].strip() for k in FIELDS):
        raise ValueError("Missing or empty required field")
    result.update(interpret(row["expression"].strip(), row["profile"].strip(), row["year_style"].strip()))
    result["status"] = "ambiguous" if len(result["alternatives"]) > 1 else "resolved"
    return result


def audited_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, strict=True)
        names = reader.fieldnames or []
        if len(names) != len(set(names)) or set(names) != set(FIELDS):
            raise ValueError(f"Expected precisely the CSV columns {', '.join(FIELDS)}")
        for row in reader:
            try:
                if None in row:
                    raise ValueError("Too many CSV fields")
                result = audit(row)
            except ValueError as exc:
                result = {"status": "invalid", "input": row, "error": str(exc)}
            yield {"csv_end_line": reader.line_num, **result}


def batch(path):
    failures = False
    for row in audited_rows(path):
        print(json.dumps(row, ensure_ascii=False))
        failures |= row["status"] == "invalid"
    return int(failures)


def normalized(spans):
    """Canonical union of inclusive integer-day intervals."""
    merged = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def collate(rows):
    """Intersect the candidate day sets, retaining each original reading."""
    common = None
    for row in rows:
        if row["status"] == "invalid":
            return {"status": "invalid", "common_days": None, "readings": rows}
        spans = normalized((a["first"]["day_number"], a["last"]["day_number"])
                           for a in row["alternatives"])
        if common is None:
            common = spans
        else:
            common = normalized((max(lo, start), min(hi, end))
                                for lo, hi in common for start, end in spans
                                if lo <= end and start <= hi)
    ranges = [{"from_day": lo, "to_day": hi, "gregorian_from": str(from_day(lo, "gregorian")),
               "gregorian_to": str(from_day(hi, "gregorian"))} for lo, hi in common]
    status = "compatible" if ranges else "conflict"
    if len(rows) == 1:
        status = "single"
    return {"status": status, "common_days": ranges, "readings": rows}


def collate_file(path):
    groups = {}
    for row in audited_rows(path):
        record = row.get("record", row.get("input", {}).get("record"))
        groups.setdefault(record, []).append(row)
    errors = False
    for record, rows in groups.items():
        comparison = collate(rows)
        errors |= comparison["status"] in {"conflict", "invalid"}
        print(json.dumps({"record": record, **comparison}, ensure_ascii=False))
    return int(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    one = subs.add_parser("interpret", help="Interpret one label or START..END under an explicit document convention")
    one.add_argument("expression", help="YYYY-MM-DD or YYYY/YY-MM-DD; written years 1500–2099")
    one.add_argument("--profile", required=True, choices=PROFILES)
    one.add_argument("--year-style", required=True, choices=STYLES)
    one.add_argument("--source", help="Verbatim transcription, defaults to the supplied expression")
    many = subs.add_parser("audit", help="Read a CSV; print one JSON audit record per row")
    many.add_argument("csv")
    grouped = subs.add_parser("collate", help="Compare rows sharing a record key by intersecting their candidate days")
    grouped.add_argument("csv")
    inverse = subs.add_parser("day", help="Render an integer day number with January-numbered years")
    inverse.add_argument("number", type=int)
    args = parser.parse_args()
    try:
        if args.action == "audit":
            return batch(args.csv)
        if args.action == "collate":
            return collate_file(args.csv)
        if args.action == "day":
            if not 2200000 <= args.number <= 2550000:
                raise ValueError("Supported inverse day numbers are 2200000–2550000")
            res = {p: str(from_day(args.number, p)) for p in PROFILES}
            res.update({"day_number": args.number, "year_numbering": "jan1"})
        else:
            res = audit(dict(record="single", source=args.expression if args.source is None else args.source,
                             expression=args.expression, profile=args.profile, year_style=args.year_style))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, csv.Error) as exc:
        print(f"stylebook: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
