"""Build and query BCN1 posting indexes from newline-separated decimal IDs."""
import argparse
from contextlib import contextmanager
import json
import mmap
from pathlib import Path
from census import Index, TYPES, encode, intersection


@contextmanager
def opened(path):
    with path.open("rb") as stream:
        if not path.stat().st_size:
            raise ValueError("empty index file")
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as mapping:
            idx = Index(mapping)
            try:
                yield idx
            finally:
                idx.data.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    build = cmds.add_parser("build", help="build an index from one decimal ID per line")
    build.add_argument("ids", type=Path)
    build.add_argument("out", type=Path)
    build.add_argument("--universe", type=int, required=True, help="exclusive upper bound")
    build.add_argument("--layout", choices=TYPES, default="hybrid")
    build.add_argument("--threshold", type=int, default=4096)
    query = cmds.add_parser("query", help="count intersection of two indexes of the same layout")
    query.add_argument("left", type=Path)
    query.add_argument("right", type=Path)
    query.add_argument("--chunk", type=int, help="count only this high-16-bit key (hybrid)")
    check = cmds.add_parser("check", help="verify directory, ordering, counts and bounds")
    check.add_argument("index", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            with args.ids.open(encoding="utf8") as src:
                data = encode((int(line) for line in src if line.strip()),
                              args.universe, args.layout, args.threshold)
            args.out.write_bytes(data)
            result = {"layout": args.layout, "bytes": len(data), "file": str(args.out)}
        elif args.command == "query":
            with opened(args.left) as left, opened(args.right) as right:
                count, work = intersection(left, right, args.chunk)
            result = {"cardinality": count, **work.metrics()}
        else:
            idx = Index(args.index.read_bytes())
            idx.validate()
            result = {"valid": True, "layout": idx.mode, "bytes": len(idx.data)}
        print(json.dumps(result))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"bitmap-census: {exc}\n")


if __name__ == "__main__":
    main()
