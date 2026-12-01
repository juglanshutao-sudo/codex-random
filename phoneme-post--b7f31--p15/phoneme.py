#!/usr/bin/env python3
"""Phoneme Post — train, transcribe, audit and evaluate spelling-to-sound models."""
import argparse
import json
from pathlib import Path
import sys
from engine import corpus, decode, load, normalize, save, train
from evaluation import evaluate


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def say(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    fit = commands.add_parser("train", help="learn weights from word<TAB>phone phone pairs")
    fit.add_argument("corpus")
    fit.add_argument("output")
    fit.add_argument("--max-graph", type=int, choices=(1, 2), default=2)
    fit.add_argument("--iterations", type=int, default=4)
    fit.add_argument("--skip-unalignable", action="store_true")
    predict = commands.add_parser("predict", help="transcribe one or more spellings")
    predict.add_argument("model")
    predict.add_argument("words", nargs="+")
    predict.add_argument("--json", action="store_true", help="full precision, including best-path alignments")
    audit = commands.add_parser("rules", help="inspect all learned emissions for a spelling fragment")
    audit.add_argument("model")
    audit.add_argument("fragment")
    score = commands.add_parser("evaluate", help="score a word-disjoint labeled TSV")
    score.add_argument("model")
    score.add_argument("heldout")
    score.add_argument("--single", help="second model for a paired ablation comparison")
    score.add_argument("--pairs", help="write per-word predictions and references in JSONL")
    for cmd in (predict, score):
        cmd.add_argument("--beam", type=int, default=24)
        cmd.add_argument("--top", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        if args.action == "train":
            model = train(corpus(args.corpus), args.max_graph, args.iterations, args.skip_unalignable)
            save(args.output, model)
            say({"model": args.output, "training_words_submitted": len(model["train_words"]),
                 "skipped": model["skipped"], "trace": model["trace"]})
        elif args.action == "predict":
            model = load(read(args.model))
            results = [decode(model, w, args.beam, args.top) for w in args.words]
            if args.json:
                say(results)
            else:
                for r in results:
                    print(r["word"])
                    if r["unknown_letters"]:
                        print("  unknown letters:", ", ".join(r["unknown_letters"]))
                        continue
                    for i, c in enumerate(r["candidates"], 1):
                        path = " | ".join(f"{g}→{' '.join(p) or '∅'}" for g, p in c["alignment"])
                        print(f"  {i}  {c['probability']:8.3%}  {' '.join(c['phones']) or '∅'}\n                {path}")
                    print(f"  remaining probability  {r['other_mass']:.3%}")
        elif args.action == "rules":
            table, _ = load(read(args.model))
            g = normalize(args.fragment)
            if g not in table:
                raise ValueError(f"no learned fragment {g!r}")
            say([{"spelling": g, "phones": list(p), "weight": q}
                 for p, q in sorted(table[g].items(), key=lambda item: (-item[1], item[0]))])
        else:
            weights = {"segment": read(args.model)}
            if args.single:
                weights["single"] = read(args.single)
            report, records = evaluate(weights, corpus(args.heldout), args.beam, args.top)
            if args.pairs:
                with Path(args.pairs).open("w", encoding="utf-8") as f:
                    for row in records:
                        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True)+"\n")
            say(report)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"phoneme-post: {exc}\n")


if __name__ == "__main__":
    main()
