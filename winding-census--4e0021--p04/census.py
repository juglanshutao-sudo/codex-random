"""Measure winding classes, compare fill areas, or inspect a rational point."""
import argparse
import json
import re
import sys
from pathlib import Path

from geometry import analyze, rational, read_contours, winding_at


class CoordinateParser(argparse.ArgumentParser):
    def _parse_optional(self, token):
        # argparse already recognizes signed decimal numbers as positionals.
        # Give our exact fraction literals the same treatment.
        if re.fullmatch(r"-[0-9]+/[0-9]+", token):
            return None
        return super()._parse_optional(token)


def main():
    parser = CoordinateParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    for name, help_text in [("area","measure signed classes and both fills"),
                            ("point","classify a single Cartesian point")]:
        action = commands.add_parser(name,help=help_text)
        action.add_argument("file",help="contour JSON file, or - for standard input")
        action.add_argument("--reverse", type=int, action="append", default=[],
                            metavar="N", help="reverse 1-based contour N; repeat for multiple contours")
        if name=="area":
            action.add_argument("--bands", action="store_true", help="include an interior point and area of each bounded band")
        else:
            action.add_argument("x")
            action.add_argument("y")
    args = parser.parse_args()
    try:
        source = sys.stdin.read() if args.file=="-" else Path(args.file).read_text(encoding="utf-8")
        contours = read_contours(json.loads(source))
        if len(set(args.reverse)) != len(args.reverse) or any(i<1 or i>len(contours) for i in args.reverse):
            raise ValueError(f"--reverse requires unique contour numbers in 1..{len(contours)}")
        for i in args.reverse:
            contours[i-1].reverse()
        if args.command=="area":
            result = analyze(contours,args.bands)
        else:
            p = rational(args.x), rational(args.y)
            w = winding_at(contours,p)
            result = dict(point=list(map(str,p)), boundary=w is None, winding=w,
                          nonzero=w is None or w!=0, evenodd=w is None or w%2!=0)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2,f"error: {error}\n")


if __name__ == "__main__":
    main()
