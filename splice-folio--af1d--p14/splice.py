#!/usr/bin/env python3
"""Splice Folio command-line editor."""
import argparse
from contextlib import closing
import json
import os
import shutil
from pathlib import Path
import sqlite3
import sys
import tempfile

import folio


def input_options(parser, required):
    group = parser.add_mutually_exclusive_group(required=required)
    group.add_argument("--text", help="literal Unicode text (use --text '' for deletion)")
    group.add_argument("--file", help="UTF-8 input file, or - for standard input")


def make_parser():
    parser = argparse.ArgumentParser(description="Edit a branching Unicode piece-table archive.")
    parser.add_argument("archive", type=Path, help="path of the local SQLite folio")
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init", help="create an archive with the original text on main")
    input_options(init, False)
    fork = sub.add_parser("branch", help="create a branch from a revision or branch head")
    fork.add_argument("name")
    fork.add_argument("ref", nargs="?", default="main")
    sub.add_parser("branches", help="list branch heads and code-point lengths")
    for operation in ["splice", "graft"]:
        edit = sub.add_parser(operation, help=("replace a code-point range with literal text"
                                if operation == "splice" else "replace a range with existing source pieces"))
        edit.add_argument("branch", help="branch whose head will advance")
        edit.add_argument("start", type=int, help="inclusive code-point offset")
        edit.add_argument("end", type=int, help="exclusive code-point offset")
        edit.add_argument("--expect", metavar="rN", help="require this current head before editing")
        if operation == "splice":
            input_options(edit, True)
        else:
            edit.add_argument("donor", help="source branch or revision")
            edit.add_argument("first", type=int, help="inclusive source offset")
            edit.add_argument("last", type=int, help="exclusive source offset")
    for action, help_text in [("show","write exact UTF-8 text to standard output"),
                              ("spans","emit clipped provenance spans as JSON lines")]:
        view = sub.add_parser(action, help=help_text)
        view.add_argument("ref", nargs="?", default="main")
        view.add_argument("--start", type=int, default=0)
        view.add_argument("--end", type=int)
    locate = sub.add_parser("locate", help="describe a single code point and its origin")
    locate.add_argument("ref")
    locate.add_argument("offset", type=int)
    trace = sub.add_parser("trace", help="follow one original code point across branches or revisions")
    trace.add_argument("ref")
    trace.add_argument("offset", type=int)
    targets = trace.add_mutually_exclusive_group()
    targets.add_argument("--at", metavar="REF", nargs="+", help="look in these branches or revisions")
    targets.add_argument("--all", action="store_true", help="look in all revisions, in creation order")
    log = sub.add_parser("log", help="show all revisions, or ancestors of a ref")
    log.add_argument("ref", nargs="?")
    sub.add_parser("stats", help="count revisions, chunks, stored and logical code points")
    return parser


def read_input(args):
    if args.file == "-":
        return sys.stdin.buffer.read().decode("utf-8")
    if args.file is not None:
        return Path(args.file).read_bytes().decode("utf-8")
    return args.text or ""


def new_archive(args):
    text = read_input(args)
    # Exclusive creation also protects an existing empty file or unrelated database.
    fd = os.open(args.archive, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(folio.connect(args.archive, write=True)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            folio.initialize(db, text)
    except Exception:
        args.archive.unlink()
        raise
    print("main\tr1")


def emit(data):
    print(json.dumps(data, ensure_ascii=False))


def inspect(db, args):
    if args.action == "branches":
        print("branch\thead\tcode_points")
        for name, head, size in db.execute("SELECT name,head,size FROM branches "
                                          "JOIN revisions ON id=head ORDER BY name"):
            print(f"{name}\tr{head}\t{size}")
        return
    if args.action == "log":
        select = "SELECT id,parent,born_on,operation,size,detail FROM revisions "
        if args.ref:
            rev, _ = folio.revision(db, args.ref)
            rows = db.execute("WITH RECURSIVE path(k) AS (VALUES(?) UNION ALL "
                              "SELECT parent FROM revisions JOIN path ON id=k WHERE parent IS NOT NULL) "
                              + select + "JOIN path ON id=k ORDER BY id DESC", (rev,))
        else:
            rows = db.execute(select + "ORDER BY id DESC")
        print("revision\tparent\tbirth_branch\toperation\tcode_points\tchange")
        for rev, parent, name, operation, size, detail in rows:
            print(f"r{rev}\t{('r'+str(parent)) if parent else '-'}\t{name}\t{operation}\t{size}\t{detail}")
        return
    if args.action == "stats":
        revisions, logical = db.execute("SELECT count(*),sum(size) FROM revisions").fetchone()
        chunks, stored = db.execute("SELECT count(*),coalesce(sum(length(data)),0)/4 FROM chunks").fetchone()
        pieces, = db.execute("SELECT count(*) FROM pieces").fetchone()
        emit(dict(revisions=revisions, chunks=chunks, pieces=pieces,
                  stored_code_points=stored, logical_code_points_across_revisions=logical))
        return
    if args.action in ("locate", "trace"):
        rev, piece, char = folio.anchor(db, args.ref, args.offset)
        origin = dict(origin=f"r{piece.origin}", source_offset=piece.source)
        if args.action == "locate":
            emit(dict(revision=f"r{rev}", offset=args.offset, character=char,
                      unicode=f"U+{ord(char):04X}", **origin))
            return
        if args.at:
            targets = [(ref, folio.revision(db, ref)[0]) for ref in args.at]
        elif args.all:
            targets = ((f"r{r}",r) for (r,) in db.execute("SELECT id FROM revisions ORDER BY id"))
        else:
            targets = db.execute("SELECT name,head FROM branches ORDER BY name")
        for label, target in targets:
            positions = folio.source_positions(db, target, piece.origin, piece.source)
            emit(dict(target=label, revision=f"r{target}", character=char, **origin, offsets=positions))
        return
    rev, size = folio.revision(db, args.ref)
    end = size if args.end is None else args.end
    folio.bounds(size, args.start, end)
    # A bad late piece must not publish a valid-looking prefix. Keep small exports in memory.
    with tempfile.SpooledTemporaryFile(max_size=1 << 20) as ready:
        for pos, piece in folio.spans(db, rev, args.start, end):
            value = folio.fragment(db, piece)
            if args.action == "show":
                ready.write(value.encode("utf-8"))
            else:
                row = dict(revision=f"r{rev}", start=pos, end=pos + piece.count,
                           origin=f"r{piece.origin}", source_start=piece.source,
                           source_end=piece.source + piece.count, text=value)
                ready.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
        ready.seek(0)
        shutil.copyfileobj(ready, sys.stdout.buffer)


def run(args):
    if args.action == "init":
        new_archive(args)
        return
    write = args.action in ("splice", "graft", "branch")
    content = read_input(args) if args.action == "splice" else None
    with closing(folio.connect(args.archive, write=write)) as db, db:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        folio.check_format(db)
        if write:
            # Format 1 archives predating reverse lookup gain the index on their next edit.
            db.execute(folio.REVERSE_INDEX)
        if args.action == "branch":
            new = folio.branch(db, args.name, args.ref)
            name = args.name
        elif args.action in ("splice", "graft"):
            donor = (args.donor,args.first,args.last) if args.action == "graft" else None
            name = args.branch
            new = folio.splice(db, name, args.start, args.end, text=content, donor=donor, expect=args.expect)
        else:
            inspect(db, args)
            return
    print(f"{name}\tr{new}")


def main():
    try:
        run(make_parser().parse_args())
    except BrokenPipeError:
        return 1
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"splice: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
