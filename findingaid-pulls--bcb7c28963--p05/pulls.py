#!/usr/bin/env python3
"""Browse an EAD3 inventory and prepare local, reviewable retrieval slips."""
import argparse
import csv
import io
import json
from pathlib import Path
import os
import sys
import tempfile
import xml.etree.ElementTree as ET

from findingaid import Problem, make_slip
from receipt import issue, read_inventory, recheck


def describe(c):
    return " ".join(part for part in (c["type"] or "container", c["indicator"]) if part)


def location_groups(pull):
    groups = {}
    for loc in pull["locations"]:
        interior = loc["containers"][1:]
        key = tuple((c["type"], c["indicator"], c["physical_id"]) for c in interior)
        if key not in groups:
            groups[key] = []
        groups[key].append(loc)
    return groups.values()


def identifiers(source):
    numbers = []
    for number in source["unitids"]:
        qualifiers = [number.get("localtype") or number.get("label") or "unitid"]
        qualifiers.extend(f"{k}={number[k]}" for k in ("countrycode", "repositorycode", "identifier") if k in number)
        numbers.append(f"{'/'.join(qualifiers)}={number['value']}")
    return ", ".join(numbers)


def source_numbers(path):
    return "  /  ".join(f"{s['component']} {s['otherlevel'] or s['level']} [{identifiers(s)}]"
                        for s in path if s["unitids"])


def sheet(slip):
    c = slip["collection"]
    lines = ["ARCHIVAL PULL SHEET", f"{c['repository']}  {c['unitid']}  {c['title']}".strip(),
             f"Finding aid: {c['recordid'] or '(no recordid)'}",
             f"Selected: {', '.join(slip['selections'])}",
             f"Status: {'REVIEW NEEDED' if not slip['ready'] else 'READY FOR STAFF REVIEW'}",
             f"Physical pulls: {len(slip['pulls'])} | Unresolved: {len(slip['issues'])}"]
    for number, pull in enumerate(slip["pulls"], 1):
        lines.extend(["", f"{number}. {describe(pull)}  [{pull['physical_id'] or pull['identity_basis']}]"])
        for group in location_groups(pull):
            interior = group[0]["containers"][1:]
            lines.append("   " + (" / ".join(describe(c) for c in interior) or "(whole container)"))
            for loc in group:
                lines.append(f"     {loc['component']}  {loc['unitid']}  {loc['description_path']}")
                if numbers := source_numbers(loc["source_path"]):
                    lines.append("       References: " + numbers)
                if owner := loc.get("physical_source_path"):
                    lines.append(f"       Outer container declared at {owner[-1]['component']} {owner[-1]['title']}")
                    if numbers := source_numbers(owner):
                        lines.append("       Container references: " + numbers)
                for note in loc["access_notes"]:
                    lines.append(f"       Access note: {note}")
                if "same-did" in loc["links"]:
                    lines.append("       Location inferred from the only enclosing box in this did.")
    if slip["issues"]:
        lines.extend(["", "STAFF EXCEPTIONS"])
        for issue in slip["issues"]:
            lines.append(f"  {issue.get('component') or issue.get('selector')}  {issue['code']}  {issue['detail']}")
            if numbers := source_numbers(issue.get("source_path", [])):
                lines.append("       References: " + numbers)
    return "\n".join(lines) + "\n"


def listing(aid, query, physical_id=None):
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    columns = ["path", "xml_id", "level", "unitid", "containers", "description", "references"]
    matches = {}
    for key, unit in aid.units.items():
        desc = aid.path_label(key)
        path_numbers = source_numbers([parent.source() for parent in aid.ancestry(key)])
        haystack = " ".join((unit.identifier, path_numbers, desc, key))
        if query.casefold() in haystack.casefold():
            matches[key] = [key, unit.identifier, unit.level, unit.call_number, len(unit.containers),
                            desc, path_numbers]
    if physical_id is None:
        writer.writerow(columns)
        writer.writerows(matches.values())
        return output.getvalue(), []
    candidates = [key for key in matches if aid.units[key].containers or not aid.units[key].children]
    resolved = make_slip(aid, candidates, exact=True)
    found = {loc["component"] for p in resolved["pulls"] if p["physical_id"] == physical_id
             for loc in p["locations"]}
    writer.writerow([*columns, "physical_id"])
    writer.writerows([*row, physical_id] for key, row in matches.items() if key in found)
    return output.getvalue(), resolved["issues"]


def emit(content, destination, source):
    if destination is None:
        sys.stdout.write(content)
        return
    if destination.resolve() == source.resolve() or (destination.exists() and destination.samefile(source)):
        raise Problem("SOURCE_PATH", "Choose an output path distinct from the input XML.")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False, mode="w",
                                         encoding="utf-8", newline="") as handle:
            temp = Path(handle.name)
            handle.write(content)
        os.replace(temp, destination)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    browse = cmd.add_parser("list", help="list component paths and local container counts (TSV)")
    browse.add_argument("xml", type=Path)
    browse.add_argument("--query", default="", help="case-insensitive path, title, identifier or call number")
    browse.add_argument("--physical-id", help="only components resolving to this exact outer containerid")
    pull = cmd.add_parser("pull", help="prepare a physical retrieval worksheet")
    pull.add_argument("xml", type=Path)
    pull.add_argument("selectors", nargs="+", help="component XML ids or listed @paths; @0 is the collection")
    pull.add_argument("--exact", action="store_true", help="include only named components, omitting their descendants")
    pull.add_argument("--trust-series-labels", action="store_true",
                      help="operator confirms unbarcoded matching labels are unique within each series")
    pull.add_argument("--format", choices=["text", "json"], default="text")
    pull.add_argument("-o", "--output", type=Path, help="write the result atomically to this file")
    check = cmd.add_parser("recheck", help="replay a saved JSON worksheet against a current EAD3 export")
    check.add_argument("xml", type=Path)
    check.add_argument("worksheet", type=Path)
    args = parser.parse_args(argv)
    try:
        archive, fingerprint = read_inventory(args.xml)
        if args.action == "recheck":
            status, message = recheck(archive, fingerprint, args.worksheet)
            sys.stdout.write(message)
            return status
        if args.action == "list":
            rows, issues = listing(archive, args.query, args.physical_id)
            emit(rows, None, args.xml)
            for item in issues:
                print(f"{item['component']} {item['code']}: {item['detail']}", file=sys.stderr)
            return 2 if issues else 0
        result = issue(archive, fingerprint, args.selectors, exact=args.exact,
                       trust_labels=args.trust_series_labels)
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else sheet(result)
        emit(rendered, args.output, args.xml)
        return 0 if result["ready"] else 2
    except (OSError, ET.ParseError, Problem) as error:
        print(f"{getattr(error, 'code', 'INPUT_OUTPUT')}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
