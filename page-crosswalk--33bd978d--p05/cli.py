#!/usr/bin/env python3
"""Look up stable page labels in a local EPUB 3 file."""
import argparse
import csv
import json
import sys
import unicodedata
from zipfile import BadZipFile

from crosswalk import InputError, load


def plain(value):
    return "".join(c if unicodedata.category(c) != "Cc" else " " for c in str(value))


def summary(report):
    print(plain(report["title"]))
    print("Pagination source:", plain(", ".join(report["pagination_sources"]) or "unspecified"))
    counts = ", ".join(f"{n} {status}" for status, n in report["counts"].items())
    print("Page entries:", counts or "none")


def page_line(page):
    ref = page["reference"]
    if not ref:
        ref = page["listed_href"] or f'{page["file"]} (element {page["position"]}, no unique ID)'
    print(plain(f'{page["label"] or "(unlabelled)"}  {ref}  [{page["status"]}]  {page["section"]}'))
    if page["status"] == "label-conflict":
        print(plain(f'    Body marker label: {page["marker_label"]!r}'))


def cli(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
            ("audit", "Find gaps and conflicting print-page evidence"),
            ("index", "Export the complete page crosswalk"),
            ("page", "Find EPUB destinations by exact print label"),
            ("locate", "Find the page containing a root-relative EPUB path#ID")]:
        sub = subs.add_parser(name, help=desc, description=desc)
        sub.add_argument("book", help="Local .epub file")
        if name in ("page", "locate"):
            sub.add_argument("query", metavar="LABEL" if name == "page" else "PATH[#ID]")
        formats = ["text", "json", "csv"] if name == "index" else ["text", "json"]
        sub.add_argument("--format", choices=formats, default="text", help="Output format")
        if name == "audit":
            sub.add_argument("--fail-on", choices=["error", "warning", "never"], default="error",
                             help="Exit 1 at this severity or higher (default: error)")
    opt = parser.parse_args(args)
    try:
        index = load(opt.book)
        if opt.command == "page":
            result = index.lookup(opt.query)
        elif opt.command == "locate":
            result = index.locate(opt.query)
        else:
            result = index.report()
    except (InputError, OSError, BadZipFile, EOFError) as exc:
        if opt.format == "json":
            print(json.dumps({"error": str(exc), "state": "input-error"}, ensure_ascii=False))
        else:
            print("Cannot index this input:", plain(exc), file=sys.stderr)
        return 2
    if opt.command in {"page", "locate"}:
        result["title"] = index.title
        result["pagination_sources"] = index.page_sources
        if opt.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(plain(f'{result["state"]}  {opt.query}'))
            print("Pagination source:", plain(", ".join(index.page_sources) or "unspecified"))
            if result.get("reason"):
                print(plain(result["reason"]))
            if result.get("basis"):
                print(plain(f'{result["basis"]} · {result["section"]}'))
            for row in result["pages"]:
                page_line(row)
        return {"found": 0, "not-found": 3, "ambiguous": 4, "unresolved": 5}[result["state"]]
    if opt.format == "json":
        if opt.command == "audit":
            del result["pages"]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif opt.format == "csv":
        cols = ["label", "reference", "status", "marker_label", "section", "file", "position", "source", "listed_href", "text_slot", "utf16_offset"]
        writer = csv.DictWriter(sys.stdout, fieldnames=cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["pages"])
    else:
        summary(result)
        if opt.command == "index":
            for page in result["pages"]:
                page_line(page)
        else:
            print(f'Findings: {len(result["findings"])}')
            for issue in result["findings"]:
                print(plain(f'[{issue["severity"]}] {issue["code"]} • {issue["location"]} • {issue["detail"]}'))
                print(plain(f'    {issue["action"]}'))
    if opt.command == "audit" and opt.fail_on != "never":
        levels = {"info": 0, "warning": 1, "error": 2}
        if any(levels[f["severity"]] >= levels[opt.fail_on] for f in result["findings"]):
            return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except BrokenPipeError:
        sys.exit(0)
