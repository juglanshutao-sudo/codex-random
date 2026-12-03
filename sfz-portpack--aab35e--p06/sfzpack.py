"""Collect the static dependencies of an SFZ instrument and verify its portable ZIP."""

import argparse
from pathlib import Path
import zipfile
import zlib

from sfzarchive import check, inventory, pack, serialize
from sfzdeps import PackError


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="print a JSON manifest of the referenced files")
    build = sub.add_parser("pack", help="build and reopen a ZIP")
    for command in (scan, build):
        command.add_argument("root", type=Path, help="library root")
        command.add_argument("entry", help="entry SFZ relative to the library root")
    build.add_argument("destination", type=Path, help="new ZIP path")
    reopen = sub.add_parser("check", help="reopen a ZIP under a fresh root and verify hashes")
    reopen.add_argument("package", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            print(serialize(inventory(args.root, args.entry)), end="")
        else:
            if args.command == "pack":
                manifest = pack(args.root, args.entry, args.destination)
                print(f"Wrote {args.destination}")
            else:
                manifest = check(args.package)
            print(f"Verified {manifest['entry']} with {len(manifest['files'])} referenced files")
    except (PackError, OSError, zipfile.BadZipFile, NotImplementedError, zlib.error, EOFError) as exc:
        parser.exit(1, f"sfzpack: {exc}\n")


if __name__ == "__main__":
    main()
