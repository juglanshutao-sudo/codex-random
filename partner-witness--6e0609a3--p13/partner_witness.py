#!/usr/bin/env python3
"""Exact single-edge stable matching decisions and independently replayable reports."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from audit import verify
from explanation import explain
from matching import Invalid, Profile, atlas, certificate


def load(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Invalid(f"duplicate JSON key {key!r}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def save(report, destination):
    content = report if isinstance(report, str) else json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if destination is None:
        sys.stdout.write(content)
        return
    tmp = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(content)
        os.replace(tmp, destination)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {"map": "enumerate supported partners and certify every edge",
                    "pair": "decide whether a specified left/right pair can occur",
                    "check": "find blocking pairs in a user-supplied bijection",
                    "verify": "verify an exported map or pair against the original preferences"}
    descriptions["explain"] = "explain a forced pair in original rank order"
    for name, help_text in descriptions.items():
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("profile", type=Path)
        if name in ("pair", "explain"):
            cmd.add_argument("left")
            cmd.add_argument("right")
        if name in ("check", "verify"):
            cmd.add_argument("document", type=Path, help="assignment JSON or certificate JSON")
        cmd.add_argument("-o", "--output", type=Path, help="write JSON to a file (default stdout)")
    args = parser.parse_args(argv)
    try:
        sources = [args.profile]
        if hasattr(args, "document"):
            sources.append(args.document)
        if args.output and args.output.resolve() in [p.resolve() for p in sources]:
            raise Invalid("output must differ from all inputs")
        profile = Profile(load(args.profile))
        exit_code = 0
        if args.command == "map":
            report = atlas(profile)
        elif args.command == "pair":
            report = certificate(profile, args.left, args.right)
        elif args.command == "explain":
            report = "\n".join(explain(profile, certificate(profile, args.left, args.right))) + "\n"
        elif args.command == "verify":
            count = verify(profile, load(args.document))
            report = {"verified": True, "decisions_checked": count}
        else:
            blocking = profile.blockers(load(args.document))
            report = {"stable": not blocking, "blocking_pairs": blocking}
            exit_code = 1 if blocking else 0
        save(report, args.output)
        return exit_code
    except (OSError, ValueError, KeyError, TypeError, IndexError, UnicodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
