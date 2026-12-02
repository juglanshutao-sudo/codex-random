#!/usr/bin/env python3
"""Inspect and replay monotone binary page codes. All output is JSON."""
import argparse
import json
import sys
from core import Analysis, BOOKS, load_book, POLICIES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("compare", help="compare three update policies")
    compare.add_argument("book", nargs="?", help="preset name or JSON file; omit for all presets")
    replay = sub.add_parser("replay", help="replay a sequence, stopping at its first failure")
    replay.add_argument("book")
    replay.add_argument("messages", nargs="+", type=int)
    replay.add_argument("--policy", choices=POLICIES, default="maximin")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            books = [load_book(args.book)] if args.book else BOOKS.values()
            result = [Analysis(b, p).summary() for b in books for p in POLICIES]
        else:
            book = load_book(args.book)
            if any(not 0 <= m < book.symbols for m in args.messages):
                raise ValueError(f"all requests must be in 0..{book.symbols - 1}")
            steps = Analysis(book, args.policy).trace(args.messages)
            result = dict(book=book.name, policy=args.policy, steps=steps,
                          accepted=sum(step["accepted"] for step in steps),
                          flips=sum(step["flips"] for step in steps))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"wom: {exc}\n")


if __name__ == "__main__":
    main()
