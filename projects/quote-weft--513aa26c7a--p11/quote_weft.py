"""Author a miniature English double acrostic from an editable JSON draft."""
import argparse
import csv
import io
import json
import os
import re
from pathlib import Path
from shutil import rmtree
from string import ascii_uppercase
import sys
from tempfile import mkdtemp

from press import sheet
from weft import DraftError, bind, check, parse_draft, search


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DraftError(f"duplicate JSON field or answer {key!r}")
        result[key] = value
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_keys)


def write_edition(edition, dest):
    check(edition)
    dest = Path(dest)
    if dest.exists():
        raise DraftError("output path already exists; choose a new edition directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(mkdtemp(dir=dest.parent, prefix=".weft-"))
    try:
        files = {"edition.json": json.dumps(edition, ensure_ascii=False, indent=2)+"\n",
                 "worksheet.svg": sheet(edition, False), "answer.svg": sheet(edition, True)}
        stream = io.StringIO()
        key = csv.writer(stream, lineterminator="\n")
        key.writerow(("revision", "quote_number", "slot", "answer_position", "letter"))
        rows = []
        for i, (word, numbers) in enumerate(zip(edition["answers"], edition["numbers"])):
            rows.extend((n, ascii_uppercase[i], j, char) for j, (n, char) in enumerate(zip(numbers, word), 1))
        for row in sorted(rows):
            key.writerow((edition["revision"], *row))
        files["key.csv"] = stream.getvalue()
        for name, data in files.items():
            (stage/name).write_text(data, encoding="utf-8")
        os.rename(stage, dest)
    finally:
        if stage.exists():
            rmtree(stage)


def selection_token(value):
    match = re.fullmatch(r"([1-9]|1[0-2])\.([0-9a-f]{64})", value)
    if not match:
        raise argparse.ArgumentTypeError("use a selection token from solve --show")
    return int(match[1]), value


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for name, help_text in (("solve", "count completions within a state budget"),
                            ("make", "solve and print a new edition")):
        p = commands.add_parser(name, help=help_text)
        p.add_argument("draft")
        if name == "make":
            p.add_argument("directory")
            p.add_argument("--choose", type=selection_token, metavar="TOKEN",
                           help="print a specific candidate returned by solve --show")
        else:
            p.add_argument("--show", type=int, choices=range(1, 13), metavar="1..12",
                           help="list this many candidates and their changes from the first")
        p.add_argument("--lock", action="append", default=[], metavar="SLOT=WORD")
        p.add_argument("--unlock", action="append", default=[], metavar="SLOT")
        p.add_argument("--budget", type=int, default=20000)
    p = commands.add_parser("check", help="reopen and verify an edition")
    p.add_argument("edition")
    p = commands.add_parser("export", help="regenerate all sheets and the key from a verified edition")
    p.add_argument("edition")
    p.add_argument("directory")
    args = cli.parse_args(argv)
    if args.action in ("solve", "make"):
        draft = parse_draft(load(args.draft))
        for slot in args.unlock:
            if slot not in draft["locks"]:
                raise DraftError(f"slot {slot!r} has no lock to remove")
            del draft["locks"][slot]
        for entry in args.lock:
            slot, sep, word = entry.partition("=")
            if not sep:
                raise DraftError("expected --lock SLOT=WORD")
            draft["locks"][slot] = word
        selection = getattr(args, "choose", None)
        limit = selection[0] if selection else (getattr(args, "show", None) or 0)
        report = search(draft, args.budget, show=limit)
        if args.action == "make" and report["status"] == "solved":
            if selection:
                rank, token = selection
                candidates = report.pop("candidates")
                if len(candidates) < rank or candidates[rank-1]["selection"] != token:
                    raise DraftError("candidate no longer matches this draft; run solve --show again")
                report["answers"] = candidates[rank-1]["answers"]
                report["selected_rank"] = rank
            edition = bind(draft, report["answers"])
            write_edition(edition, args.directory)
            report["revision"] = edition["revision"]
        print(json.dumps(report, indent=2))
        return {"solved": 0, "unsatisfiable": 1, "budget": 3}[report["status"]]
    edition = check(load(args.edition))
    if args.action == "export":
        write_edition(edition, args.directory)
    print(json.dumps({"status": "verified", "revision": edition["revision"], "cells": sum(map(len, edition["answers"]))}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (DraftError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"quote-weft: {exc}", file=sys.stderr)
        sys.exit(2)
