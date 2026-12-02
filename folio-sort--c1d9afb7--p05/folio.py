#!/usr/bin/env python3
"""Folio Sort – audit identifiers before a MARCXML import."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

import worksheets

N = "{http://www.loc.gov/MARC21/slim}"
ISBN_TEXT = re.compile(
    r"\s*(?:ISBN(?:-1[03])?\s*:?\s*)?"
    r"([0-9][0-9Xx -]*[0-9Xx])"
    r"\s*(?:\([^()]+\)\s*)*:?\s*", re.IGNORECASE | re.ASCII)


class InputError(ValueError):
    pass


class MarcBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise InputError("Document type declarations are outside the MARCXML import profile")


def isbn13_check(prefix):
    return str(-sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(prefix)) % 10)


def normalize_isbn(value):
    match = ISBN_TEXT.fullmatch(value)
    if match is None:
        return "bad_format", None
    digits = match[1].replace("-", "").replace(" ", "").upper()
    if re.fullmatch("[0-9]{9}[0-9X]", digits):
        values = [int(c) if c != "X" else 10 for c in digits]
        if sum((10 - i) * n for i, n in enumerate(values)) % 11:
            return "bad_checksum", None
        prefix = "978" + digits[:9]
        return "usable", prefix + isbn13_check(prefix)
    if not re.fullmatch("[0-9]{13}", digits):
        return "bad_format", None
    if not digits.startswith(("978", "979")) or digits.startswith("9790"):
        return "bad_prefix", None
    if digits[-1] != isbn13_check(digits[:-1]):
        return "bad_checksum", None
    return "usable", digits


def title_key(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(" " if unicodedata.category(c).startswith("P") else c
                            for c in text).split())


def extract(element, source, index, reviewable=False):
    ref = f"{source}:{index}"
    control = {"001": [], "003": []}
    isbns, issues, titles, editions = [], [], [], []
    counts = Counter()
    for field in element:
        tag = field.get("tag")
        if field.tag == N + "leader":
            continue
        if field.tag not in {N + "controlfield", N + "datafield"}:
            raise InputError(f"{ref} unexpected record element {field.tag!r}")
        counts[tag] += 1
        stem = f"{tag}[{counts[tag]}]"
        if field.tag == N + "controlfield":
            if tag in control:
                if len(field):
                    raise InputError(f"{ref} {stem} control field contains a child element")
                control[tag].append({"field": stem, "raw": field.text or ""})
            continue
        if tag not in {"020", "245"} and not (reviewable and tag == "250"):
            continue
        subs = []
        for position, child in enumerate(field, 1):
            if child.tag != N + "subfield" or len(child):
                raise InputError(f"{ref} {stem} expected a MARCXML text subfield")
            code = child.get("code", "")
            value = child.text or ""
            if not code.strip():
                issues.append({"record": ref, "field": f"{stem}/subfield[{position}]",
                               "kind": "missing_subfield_code", "raw": value})
            else:
                subs.append((code, value))
        if tag == "250":
            editions.extend(value for code, value in subs if code in {"a", "b"})
            continue
        if tag == "245":
            titles.extend(value for code, value in subs if code in {"a", "b", "n", "p"})
            continue
        qualifiers = [value for code, value in subs if code == "q"]
        if not any(code in {"a", "z"} for code, _ in subs):
            for occurrence, value in enumerate(qualifiers, 1):
                issues.append({"record": ref, "field": f"{stem}$q[{occurrence}]",
                               "kind": "orphan_qualifier", "raw": value})
        subcounts = Counter()
        for code, value in subs:
            if code not in {"a", "z"}:
                continue
            subcounts[code] += 1
            location = f"{stem}${code}[{subcounts[code]}]"
            status, canonical = normalize_isbn(value)
            if code == "z":
                status, canonical = "canceled", None
            entry = {"field": location, "raw": value, "status": status,
                     "isbn13": canonical, "qualifiers": qualifiers}
            isbns.append(entry)
            if status not in {"usable", "canceled"}:
                issues.append({"record": ref, "field": location, "kind": status, "raw": value})
    identity = []
    for tag in control:
        values = control[tag]
        if len(values) > 1:
            status = "repeated"
        elif not values or not values[0]["raw"].strip():
            status = "missing"
        else:
            identity.append(values[0]["raw"].strip())
            continue
        issues.append({"record": ref, "field": tag, "kind": f"{status}_{tag}",
                       "raw": [v["raw"] for v in values]})
    record = {"ref": ref, "source": source, "record": index, "title": " ".join(titles),
            "identity": list(reversed(identity)) if len(identity) == 2 else None,
              "control": control, "isbns": isbns}
    if reviewable:
        record["record_sha256"] = worksheets.record_digest(element)
        record["edition"] = editions
    return record, issues


def read_records(path, source, reviewable):
    try:
        try:
            root = ET.parse(path, parser=ET.XMLParser(target=MarcBuilder())).getroot()
        except (ValueError, LookupError) as exc:
            # Expat uses ValueError for an encoding it recognizes but cannot read.
            raise InputError(str(exc)) from exc
        if root.tag == N + "record":
            records = [root]
        elif root.tag == N + "collection":
            records = root
        else:
            raise InputError(f"expected MARC21/slim collection or record, found {root.tag!r}")
        for number, element in enumerate(records, 1):
            if element.tag != N + "record":
                raise InputError(f"expected record in collection, found {element.tag!r}")
            yield extract(element, source, number, reviewable)
    except (ET.ParseError, InputError) as exc:
        raise InputError(f"{path}: {exc}") from exc


def group_records(records):
    control, isbn = defaultdict(list), defaultdict(list)
    for record in records:
        if record["identity"] is not None:
            control[tuple(record["identity"])].append(record)
        for number in sorted({s["isbn13"] for s in record["isbns"] if s["isbn13"]}):
            isbn[number].append(record)
    groups = []
    for family, mapping in (("control", control), ("isbn", isbn)):
        for key, members in sorted(mapping.items()):
            if len(members) < 2:
                continue
            titles = {title_key(r["title"]) for r in members} - {""}
            if family == "control":
                kind = "control_conflict" if len(titles) > 1 else "control_duplicate"
            else:
                kind = "isbn_title_conflict" if len(titles) > 1 else "edition_hint"
            groups.append({"kind": kind, "key": key, "records": [r["ref"] for r in members]})
    return groups


def audit(paths, reviewable=False):
    seen = set()
    sources, records, issues = [], [], []
    for number, path in enumerate(paths, 1):
        stat = path.stat()
        identity = stat.st_dev, stat.st_ino
        if identity in seen:
            raise InputError(f"repeated input file: {path}")
        seen.add(identity)
        for record, problems in read_records(path, number, reviewable):
            records.append(record)
            issues.extend(problems)
        sources.append({"id": number, "path": str(path)})
    groups = group_records(records)
    return {"schema": "folio-sort/1", "sources": sources, "records": records,
            "groups": groups, "issues": issues,
            "summary": {"records": len(records), "groups": len(groups), "issues": len(issues)}}


def quoted(value):
    return json.dumps(value, ensure_ascii=False)


def render(report):
    total = report["summary"]
    lines = [f"Folio Sort | {total['records']} records | {total['groups']} groups | {total['issues']} field issues"]
    for source in report["sources"]:
        lines.append(f"Source {source['id']}  {quoted(source['path'])}")
    lookup = {rec["ref"]: rec for rec in report["records"]}
    for group in report["groups"]:
        lines.append(f"\n{group['kind']}  {quoted(group['key'])}")
        if "review" in group:
            review = group["review"]
            lines.append(f"  review {review['status']}  {quoted(review['note'])}")
            if review["status"] == "changed":
                lines.append(f"  prior {review['prior_decision']}  {quoted(review['prior_note'])}")
        for ref in group["records"]:
            record = lookup[ref]
            lines.append(f"  {ref}  {quoted(record['title'])}")
            if record.get("edition"):
                lines.append(f"       edition  {quoted(record['edition'])}")
            for item in worksheets.evidence_for(group, record):
                lines.append(f"       {item['field']}  {quoted(item['raw'])}")
    for issue in report["issues"]:
        lines.append(f"\n{issue['kind']}  {issue['record']}  {issue['field']}  {quoted(issue['raw'])}")
    for case in report.get("retired_cases", []):
        lines.append(f"\nretired  {case['kind']}  {quoted(case['key'])}  "
                     f"{case['decision']}  {quoted(case['note'])}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+", help="MARCXML record or collection files")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--worksheet", action="store_true", help="emit an editable JSON group-review worksheet")
    formats.add_argument("--json", action="store_true", help="emit a machine-readable report with all fields audited")
    parser.add_argument("--output", type=Path, help="save to a new file (default: stdout)")
    parser.add_argument("--fail-on-findings", action="store_true", help="exit 1 if there are groups or field issues")
    parser.add_argument("--decisions", type=Path, metavar="WORKSHEET",
                        help="apply previous decisions where group evidence still matches")
    args = parser.parse_args(argv)
    try:
        reviewable = args.worksheet or args.decisions is not None
        try:
            prior = worksheets.read_decisions(args.decisions) if args.decisions else {}
        except ValueError as exc:
            raise InputError(str(exc)) from exc
        report = audit(args.files, reviewable)
        if reviewable:
            worksheets.attach_reviews(report, prior)
        if args.worksheet:
            output = json.dumps(worksheets.worksheet(report), ensure_ascii=False, indent=2)
        elif args.json:
            output = json.dumps(report, ensure_ascii=False, indent=2)
        else:
            output = render(report)
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(output + "\n")
        else:
            print(output)
    except (OSError, InputError, UnicodeError) as exc:
        print(f"folio: {exc}", file=sys.stderr)
        return 2
    return int(args.fail_on_findings and bool(report["groups"] or report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
