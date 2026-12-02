"""Train, inspect, apply and evaluate a portable byte-pair model."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from lexicon import Model, atomic_write, train, unique_object


def show(value):
    print(json.dumps(value, ensure_ascii=True, indent=2))


def audit(model, path, *, curve=False):
    rows = []
    uses = [0] * len(model.rules)
    seen = set()
    with Path(path).open(encoding="utf-8") as source:
        for lineno, line in enumerate(source, 1):
            try:
                row = json.loads(line, object_pairs_hook=unique_object)
                if (type(row) is not dict or set(row) != {"id", "language", "text"} or
                        any(type(v) is not str for v in row.values()) or
                        not row["id"] or not row["language"] or row["id"] in seen):
                    raise ValueError("expected a unique nonempty id, language tag and text")
                seen.add(row["id"])
                data = row["text"].encode()
            except ValueError as exc:
                raise ValueError(f"held-out line {lineno}: {exc}") from None
            spans = model.encode(data)
            ids = [s.token for s in spans]
            if curve:
                for rank, count in enumerate(model.rule_usage(spans)):
                    uses[rank] += count
            if model.decode(ids) != data:
                raise ValueError(f"roundtrip mismatch for {row['id']}")
            rows.append({"id": row["id"], "language": row["language"], "bytes": len(data),
                         "tokens": len(ids), "tokens_saved": len(data) - len(ids), "roundtrip": True})
    if not rows:
        raise ValueError("expected at least one held-out record")
    result = {"byte_baseline": sum(r["bytes"] for r in rows),
              "learned_tokens": sum(r["tokens"] for r in rows), "documents": rows}
    if curve:
        tokens = result["byte_baseline"]
        points = []
        for rank, saved in enumerate(uses):
            tokens -= saved
            points.append({"merges": rank + 1, "rank": rank, "hex": model.payload[256 + rank].hex(),
                           "training_replacements": model.rules[rank].replacements,
                           "heldout_replacements": saved, "heldout_tokens": tokens})
        result["prefix_curve"] = points
    return result


def distinct_output(target, sources):
    dest = Path(target).resolve()
    if any(Path(p).resolve() == dest for p in sources):
        raise ValueError("output must differ from each input path")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    fit = subs.add_parser("train", help="learn a model on binary/text files")
    fit.add_argument("model")
    fit.add_argument("corpora", nargs="+")
    fit.add_argument("--merges", type=int, default=64)
    fit.add_argument("--min-count", type=int, default=2)
    for cmd in ["inspect", "encode", "explain", "decode", "audit"]:
        sub = subs.add_parser(cmd)
        sub.add_argument("model")
        if cmd != "inspect":
            sub.add_argument("input")
        if cmd == "audit":
            sub.add_argument("--curve", action="store_true", help="report cost after each learned merge")
        if cmd == "decode":
            sub.add_argument("output")
    args = parser.parse_args()
    try:
        if args.action == "train":
            distinct_output(args.model, args.corpora)
            model = train((Path(p).read_bytes() for p in args.corpora), args.merges, args.min_count)
            model.save(args.model)
            show({"vocabulary": len(model.payload), "merges": len(model.rules)})
            return
        model = Model.load(args.model)
        if args.action == "inspect":
            show([{"rank": i, "id": 256 + i, "hex": model.payload[256+i].hex(), **asdict(rule)}
                  for i, rule in enumerate(model.rules)])
        elif args.action == "audit":
            show(audit(model, args.input, curve=args.curve))
        elif args.action == "decode":
            distinct_output(args.output, [args.model, args.input])
            ids = json.loads(Path(args.input).read_bytes())
            atomic_write(args.output, model.decode(ids))
        else:
            data = Path(args.input).read_bytes()
            show(model.explain(data) if args.action == "explain" else [s.token for s in model.encode(data)])
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"merge-lexicon: {exc}\n")


if __name__ == "__main__":
    main()
