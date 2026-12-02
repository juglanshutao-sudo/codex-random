#!/usr/bin/env python3
"""Phoneme Post — train, transcribe, audit and evaluate spelling-to-sound models."""
import argparse
import json
from pathlib import Path
import sys
from engine import corpus, decode, inspect_target, load, normalize, save, train
from evaluation import evaluate
from storage import distinct_output, atomic_text
from corrections import decide, apply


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
    inspect = commands.add_parser("align", help="score a specified pronunciation across every alignment")
    inspect.add_argument("model")
    inspect.add_argument("word")
    inspect.add_argument("phones", nargs="+")
    correct = commands.add_parser("correct", help="save a replayable pronunciation decision for one word")
    correct.add_argument("model")
    correct.add_argument("word")
    correct.add_argument("output", help="new JSON decision file")
    choice = correct.add_mutually_exclusive_group(required=True)
    choice.add_argument("--candidate", type=int, help="rank in the displayed candidates")
    choice.add_argument("--phones", help="edited space-separated phoneme transcription")
    correct.add_argument("--policy", choices=("add", "replace"), default="add")
    correct.add_argument("--note", default="", help="human-readable rationale or source")
    merge = commands.add_parser("apply", help="replay correction files and export a reviewed training TSV")
    merge.add_argument("model")
    merge.add_argument("corpus")
    merge.add_argument("output")
    merge.add_argument("decisions", nargs="+")
    merge.add_argument("--heldout", help="protect these reference spellings from training")
    for cmd in (predict, score, correct):
        cmd.add_argument("--beam", type=int, default=24)
        cmd.add_argument("--top", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        if args.action == "train":
            distinct_output(args.output, args.corpus)
            model = train(corpus(args.corpus), args.max_graph, args.iterations, args.skip_unalignable)
            save(args.output, model)
            say({"model": args.output, "training_words_submitted": len(model["train_words"]),
                 "skipped": model["skipped"], "trace": model["trace"]})
        elif args.action == "align":
            say(inspect_target(load(read(args.model)), args.word, args.phones))
        elif args.action == "correct":
            distinct_output(args.output, args.model)
            doc = decide(read(args.model), args.word, candidate=args.candidate, policy=args.policy,
                         phones=args.phones.split() if args.phones is not None else None,
                         note=args.note, beam=args.beam, top=args.top)
            save(args.output, doc, create_only=True)
            say({"decision": args.output, "word": doc["word"], "accepted": doc["accepted"]})
        elif args.action == "apply":
            distinct_output(args.output, args.model, args.corpus, args.heldout, *args.decisions)
            say(apply(read(args.model), corpus(args.corpus), [read(p) for p in args.decisions],
                      corpus(args.heldout) if args.heldout else {}, args.output))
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
            if args.pairs:
                distinct_output(args.pairs, args.heldout, args.model, args.single)
            weights = {"segment": read(args.model)}
            if args.single:
                weights["single"] = read(args.single)
            report, records = evaluate(weights, corpus(args.heldout), args.beam, args.top)
            if args.pairs:
                with atomic_text(args.pairs) as f:
                    for row in records:
                        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True)+"\n")
            say(report)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"phoneme-post: {exc}\n")


if __name__ == "__main__":
    main()
