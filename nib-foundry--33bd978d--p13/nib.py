#!/usr/bin/env python3
"""Local broad-nib workbench and batch SVG exporter."""
import argparse
import json
import sys
from pathlib import Path

from foundry import artwork, proof, silhouette

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Typeset a nib document")
    export.add_argument("source", type=Path)
    export.add_argument("output", type=Path)
    export.add_argument("--proof", type=Path, help="Also write a labeled proof sheet")
    studio = commands.add_parser("studio", help="Open the local stroke editor")
    studio.add_argument("--port", type=int, default=4313)
    args = parser.parse_args()
    if args.command == "studio":
        from studio import serve
        serve(args.port)
    else:
        filenames = [p.resolve() for p in (args.source, args.output, args.proof) if p]
        if len(set(filenames)) != len(filenames):
            parser.error("Input, artwork and proof must use separate files")
        doc = json.loads(args.source.read_text(encoding="utf-8"))
        shape = silhouette(doc)
        args.output.write_text(artwork(doc, shape), encoding="utf-8")
        if args.proof:
            args.proof.write_text(proof(doc, shape), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"nib: {exc}")
