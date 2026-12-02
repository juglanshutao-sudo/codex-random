#!/usr/bin/env python3
"""Map physical PDF sheets to printed folios. Physical pages start at 1."""
import argparse
import json
from pathlib import Path
import sys

from pypdf.errors import PyPdfError
from labels import FolioError, read_map
from pdfio import apply_map, publish, read_pdf

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    extract = commands.add_parser("extract", help="export current labels as an editable JSON map")
    extract.add_argument("pdf", type=Path)
    extract.add_argument("-o", "--output", type=Path, help="new map file (default: stdout)")
    lookup = commands.add_parser("lookup", help="look up a sheet or all exact matches for a label")
    lookup.add_argument("source", type=Path, help="PDF or .json page map")
    choice = lookup.add_mutually_exclusive_group(required=True)
    choice.add_argument("--label", help="exact, case-sensitive text, including any prefix")
    choice.add_argument("--page", type=int, help="one-based physical page")
    apply = commands.add_parser("apply", help="write a new incrementally updated PDF")
    apply.add_argument("pdf", type=Path)
    apply.add_argument("map", type=Path)
    apply.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "extract":
            data = read_pdf(args.pdf).record()
        elif args.command == "apply":
            mapping = read_map(args.map)
            apply_map(args.pdf, mapping, args.output)
            data = {"output": str(args.output), "pages": mapping.pages, "ranges": len(mapping.sections)}
        else:
            mapping = (read_map(args.source) if args.source.suffix.lower() == ".json"
                       else read_pdf(args.source))
            if args.page is not None:
                data = {"page": args.page, "label": mapping.label(args.page)}
            else:
                spans = mapping.find(args.label)
                data = {"label": args.label, "matches": sum(b-a+1 for a, b in spans),
                        "physical_spans": spans}
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.command == "extract" and args.output:
            publish(args.output, lambda path: path.write_text(text, encoding="utf-8"))
        else:
            sys.stdout.write(text)
        return 0
    except (FolioError, OSError, ValueError, PyPdfError, RecursionError) as exc:
        print(f"folio: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
