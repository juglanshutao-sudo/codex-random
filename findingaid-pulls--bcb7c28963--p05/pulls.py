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

from findingaid import FindingAid, Problem, make_slip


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
                for note in loc["access_notes"]:
                    lines.append(f"       Access note: {note}")
                if "same-did" in loc["links"]:
                    lines.append("       Location inferred from the only enclosing box in this did.")
    if slip["issues"]:
        lines.extend(["", "STAFF EXCEPTIONS"])
        for issue in slip["issues"]:
            lines.append(f"  {issue.get('component') or issue.get('selector')}  {issue['code']}  {issue['detail']}")
    return "\n".join(lines) + "\n"


def listing(aid, query):
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(["path", "xml_id", "level", "unitid", "containers", "description"])
    for key, u in aid.units.items():
        desc = aid.path_label(key)
        if query.casefold() in " ".join((u.identifier, u.call_number, desc, key)).casefold():
            writer.writerow([key, u.identifier, u.level, u.call_number, len(u.containers), desc])
    return output.getvalue()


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
    pull = cmd.add_parser("pull", help="prepare a physical retrieval worksheet")
    pull.add_argument("xml", type=Path)
    pull.add_argument("selectors", nargs="+", help="component XML ids or listed @paths; @0 is the collection")
    pull.add_argument("--exact", action="store_true", help="include only named components, omitting their descendants")
    pull.add_argument("--trust-series-labels", action="store_true",
                      help="operator confirms unbarcoded matching labels are unique within each series")
    pull.add_argument("--format", choices=["text", "json"], default="text")
    pull.add_argument("-o", "--output", type=Path, help="write the result atomically to this file")
    args = parser.parse_args(argv)
    try:
        archive = FindingAid(args.xml)
        if args.action == "list":
            emit(listing(archive, args.query), None, args.xml)
            return 0
        result = make_slip(archive, args.selectors, exact=args.exact, trust_labels=args.trust_series_labels)
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else sheet(result)
        emit(rendered, args.output, args.xml)
        return 0 if result["ready"] else 2
    except (OSError, ET.ParseError, Problem) as error:
        print(f"{getattr(error, 'code', 'INPUT_OUTPUT')}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
