#!/usr/bin/env python3
"""Alphabetic Press — build and compare codebooks and exchange framed messages."""
import argparse
import json
from pathlib import Path
import sys

from frames import book_for, decode, encode
from prefix import METHODS


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("compare", help="compare all three weighted lengths")
    compare.add_argument("weights", help="JSON array of [symbol, positive integer] rows")
    book = sub.add_parser("book", help="write a reusable JSON codebook to stdout")
    book.add_argument("weights")
    book.add_argument("--method", choices=METHODS, default="optimal")
    for cmd, arg in (("encode", "tokens"), ("decode", "frame")):
        runner = sub.add_parser(cmd)
        runner.add_argument("book")
        runner.add_argument(arg)
    args = parser.parse_args()
    try:
        if args.command == "compare":
            table = read(args.weights)
            books = [book_for(table, method) for method in METHODS]
            costs = {book["method"]: book["weighted_bits"] for book in books}
            result = {"total_weight": books[0]["total_weight"], "weighted_bits": costs,
                      "order_penalty_bits": costs["optimal"] - costs["huffman"],
                      "split_penalty_bits": costs["greedy"] - costs["optimal"]}
        elif args.command == "book":
            result = book_for(read(args.weights), args.method)
        elif args.command == "encode":
            result = encode(read(args.book), read(args.tokens))
        else:
            result = decode(read(args.book), read(args.frame))
    except (OSError, UnicodeError, ValueError) as err:
        parser.exit(2, f"press: {err}\n")
    json.dump(result, sys.stdout, ensure_ascii=True, indent=2)
    print()


if __name__ == "__main__":
    main()
