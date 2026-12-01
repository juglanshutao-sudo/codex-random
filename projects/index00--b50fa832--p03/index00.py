"""Attribute recorded and declared pregaps and authenticate local CD-DA PCM deliveries."""
import argparse
import struct
import sys
from pathlib import Path

from compare import compare
from delivery import checked_manifest, dump, export, rebuild, verify
from pcm import Invalid
from sheet import POLICIES, read_sheet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoding", default="utf-8-sig", help="CUE text encoding (default: UTF-8, optional BOM)")
    actions = parser.add_subparsers(dest="command", required=True)
    for name in ("ledger", "export"):
        p = actions.add_parser(name, help="list attributed spans" if name == "ledger" else "write lossless track delivery")
        p.add_argument("cue", type=Path)
        if name == "export":
            p.add_argument("directory", type=Path, help="new output directory")
        p.add_argument("--policy", choices=POLICIES, default="previous")
    p = actions.add_parser("compare", help="compare PCM, attribution and track/index marks of two CUE layouts")
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    p = actions.add_parser("verify", help="authenticate a delivery against its source CUE and PCM")
    p.add_argument("cue", type=Path)
    p.add_argument("directory", type=Path)
    p = actions.add_parser("rebuild", help="reassemble and hash-check a delivery without its original sources")
    p.add_argument("directory", type=Path)
    p.add_argument("wav", type=Path, help="new disc WAVE path")
    args = parser.parse_args(argv)
    try:
        if args.command == "rebuild":
            print("reconstructed disc PCM sha256", rebuild(args.directory, args.wav))
        elif args.command == "verify":
            manifest = checked_manifest(args.directory)
            disc = read_sheet(args.cue, manifest["policy"], args.encoding)
            print("verified disc PCM sha256", verify(disc, args.directory, manifest))
        elif args.command == "compare":
            report = compare(read_sheet(args.left, encoding=args.encoding), read_sheet(args.right, encoding=args.encoding))
            print(dump(report), end="")
            return 0 if report["equivalent"] else 1
        else:
            disc = read_sheet(args.cue, args.policy, args.encoding)
            if args.command == "ledger":
                print(dump(disc.ledger), end="")
            else:
                manifest = export(disc, args.directory)
                print(f"exported {len(manifest['output_frames'])} WAVE files, {manifest['frames']} frames, "
                      f"PCM sha256 {manifest['pcm_sha256']}")
    except (ValueError, OSError, LookupError, struct.error) as err:
        print(f"index00: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
