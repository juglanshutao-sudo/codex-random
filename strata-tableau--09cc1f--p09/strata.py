#!/usr/bin/env python3
"""Offline strict OT ranking and replay for tab-separated candidate profiles."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from prediction import predict, render_predictions
from oracle import first_order
from tableau import order_names, parse, render, replay, revise, snapshot


def save(path, data, source_path):
    if path.resolve() == source_path.resolve() or path.exists() and path.samefile(source_path):
        raise ValueError("choose an output path different from the input")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = stream.name
        try:
            stream.write(data.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            os.unlink(temporary)
            raise
    try:
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"snapshot contains duplicate JSON key {key!r}")
        value[key] = item
    return value


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    solve = commands.add_parser("solve", help="infer levels or a deletion-minimal conflict")
    solve.add_argument("source", type=Path)
    solve.add_argument("--save", metavar="JSON", type=Path)
    check = commands.add_parser("replay", help="rebuild a saved explanation from embedded TSV")
    check.add_argument("source", type=Path, metavar="JSON")
    oracle = commands.add_parser("oracle", help="independently enumerate strict total orders (up to 7 constraints)")
    oracle.add_argument("source", type=Path)
    forecast = commands.add_parser("predict", help="find all possible strict winners of unlabelled inputs")
    forecast.add_argument("source", metavar="TRAINING", type=Path)
    forecast.add_argument("query", metavar="QUERY", type=Path)
    forecast.add_argument("--check", action="store_true", help="verify by exhaustive ranking (up to 7 constraints)")
    forecast.add_argument("--json", action="store_true", help="emit structured predictions and ordering witnesses")
    edit = commands.add_parser("revise", help="write a revised copy of one input's observations")
    edit.add_argument("source", type=Path)
    edit.add_argument("--input", required=True, metavar="INPUT")
    edit.add_argument("--winner", metavar="CANDIDATE")
    edit.add_argument("--set", action="append", nargs=3, default=[], metavar=("CANDIDATE", "CONSTRAINT", "COUNT"))
    edit.add_argument("--out", required=True, type=Path, metavar="TSV")
    args = parser.parse_args(argv)
    try:
        data = args.source.read_bytes().decode("utf-8")
        if args.command == "predict":
            query = args.query.read_bytes().decode("utf-8")
            forecast = predict(parse(data), parse(query, labelled=False), args.check)
            print(json.dumps(forecast, ensure_ascii=False, indent=2) if args.json else render_predictions(forecast))
            return int(forecast["status"] == "training-conflict")
        if args.command == "revise":
            updated = revise(data, args.input, args.winner, args.set)
            save(args.out, updated, args.source)
            print(f"Saved {args.out}")
            return 0
        if args.command == "oracle":
            table = parse(data)
            pairs = []
            for candidates in table.groups.values():
                winner = next(c for c in candidates if c.winner)
                pairs.extend((winner.counts, c.counts) for c in candidates if not c.winner)
            order = first_order(len(table.constraints), pairs)
            print("CONFLICT · no total order" if order is None else
                  "RANKED · " + " > ".join(order_names(table, order)))
            return int(order is None)
        if args.command == "replay":
            document = replay(json.loads(data, object_pairs_hook=unique_object))
            print("Replay verified · source and analysis agree")
        else:
            document = snapshot(data)
            if args.save:
                save(args.save, json.dumps(document, indent=2, ensure_ascii=False) + "\n", args.source)
        print(render(document["analysis"]))
        return int(document["analysis"]["status"] == "conflict")
    except (OSError, ValueError, RecursionError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(cli())
