"""Replay rule updates, emitting one JSON record per touched, closed logical time."""
import argparse
import json
import sys
from pathlib import Path

from engine import Stream
from rules import Program


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate field {key}")
        fields[key] = value
    return fields


def replay(stream, lines):
    for line_num, s in enumerate(lines, 1):
        if not s.strip():
            continue
        try:
            event = json.loads(s, object_pairs_hook=unique_fields)
            if not isinstance(event, dict):
                raise ValueError("event must be a JSON object")
            if event.keys() == {"frontier"}:
                yield from stream.advance(event["frontier"])
                yield {"frontier": stream.frontier}
            elif event.keys() == {"time", "relation", "row", "signed_count"}:
                stream.update(event["time"], event["relation"], event["row"], event["signed_count"])
            else:
                raise ValueError("expected frontier or time/relation/row/signed_count")
        except ValueError as exc:
            raise ValueError(f"events line {line_num}: {exc}") from exc
    if stream.pending:
        raise ValueError(f"end of stream at frontier {stream.frontier}; unclosed times {sorted(stream.pending)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rules", type=Path)
    parser.add_argument("events", help="JSONL path, or - for stdin")
    parser.add_argument("--verify", action="store_true", help="recompute all relations at every touched time")
    parser.add_argument("--at", type=int, action="append", default=[], help="print closed historical snapshot; repeatable")
    parser.add_argument("--explain", nargs=3, metavar=("TIME", "RELATION", "JSON_ROW"),
                        action="append", default=[], help="emit one grounded historical proof; repeatable")
    args = parser.parse_args()
    try:
        stream = Stream(Program(args.rules.read_text(encoding="utf8")), args.verify, proofs=bool(args.explain))
        if args.events == "-":
            for record in replay(stream, sys.stdin):
                print(json.dumps(record, ensure_ascii=False))
        else:
            with open(args.events, encoding="utf8") as lines:
                for record in replay(stream, lines):
                    print(json.dumps(record, ensure_ascii=False))
        for t in args.at:
            print(json.dumps({"as_of": t, "rows": stream.snapshot(t)}, ensure_ascii=False))
        for t, relation, row in args.explain:
            proof = stream.explain(int(t), relation, json.loads(row))
            print(json.dumps({"explanation": proof}, ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"folio: {exc}\n")


if __name__ == "__main__":
    main()
