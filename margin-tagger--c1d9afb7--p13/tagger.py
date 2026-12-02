"""Train, annotate, inspect, review and evaluate an offline UPOS tagger."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zlib

from model_format import validate_model
from engine import digest, evaluate, read_corpus, train
from workflow import apply_sheet, make_sheet, make_priority_sheet, priority_rows, tokenize


def write(path, content):
    path = Path(path)
    data = content.encode("utf8")
    if path.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def read(path):
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return f.read()
    return path.read_text(encoding="utf8")


def unique_fields(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate model field {key!r}")
        value[key] = item
    return value


def load_model(path):
    try:
        model = json.loads(read(path), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError, zlib.error, gzip.BadGzipFile, EOFError) as exc:
        raise ValueError(f"invalid model file: {exc}") from exc
    return validate_model(model)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    p = cmds.add_parser("train", help="train on labelled CoNLL-U corpora")
    p.add_argument("corpus", nargs="+", type=Path)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("-o", "--output", type=Path, required=True)
    for command, hint in [("tag", "write editable token worksheet"),
                          ("review", "validate worksheet and export human decisions"),
                          ("queue", "inspect smallest top-two score gaps with context"),
                          ("evaluate", "evaluate distinct non-training sentences")]:
        p = cmds.add_parser(command, help=hint)
        p.add_argument("model", type=Path)
        p.add_argument("input", type=Path, help="labelled CoNLL-U" if command=="evaluate" else "one tokenized sentence per line")
        if command == "review":
            p.add_argument("sheet", type=Path)
            p.add_argument("--accept-rest", action="store_true", help="explicitly accept blank review cells")
        if command == "evaluate":
            p.add_argument("--review-budget", type=int, help="simulate inspection of K low-margin tokens")
        if command == "queue":
            p.add_argument("--worksheet", action="store_true", help="write an editable priority worksheet")
            p.add_argument("--limit", type=int, default=15)
        p.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)
    try:
        sources = args.corpus if args.command == "train" else [args.model, args.input]
        if args.command == "review":
            sources = sources + [args.sheet]
        if args.output and any(args.output.resolve() == path.resolve() for path in sources):
            raise ValueError("output must differ from each input")
        if args.command == "train":
            samples = [sample for path in args.corpus for sample in read_corpus(path)]
            model = train(samples, args.epochs, args.seed)
            model["training"]["sources"] = [path.name for path in args.corpus]
            write(args.output, json.dumps(model, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
            print(json.dumps(model["training"], ensure_ascii=False))
            return
        model = load_model(args.model)
        if args.command == "evaluate":
            samples = read_corpus(args.input)
            result = dict(model_sha256=digest(model), holdout_sha256=digest(samples), **evaluate(model, samples, review_budget=args.review_budget))
            output = json.dumps(result, indent=2)+"\n"
        else:
            text = read(args.input)
            if args.command == "tag":
                output = make_sheet(model, text)
            elif args.command == "review":
                output = apply_sheet(model, text, read(args.sheet), args.accept_rest)
            elif args.worksheet:
                output = make_priority_sheet(model, text, args.limit)
            else:
                sentences = tokenize(text)
                rows = priority_rows(model, sentences, args.limit)
                buffer = io.StringIO(newline="")
                writer = csv.writer(buffer, delimiter="\t", lineterminator="\n")
                writer.writerow(("sentence","token","form","suggested","runner_up","margin","vocabulary","context"))
                for sid, index, word, tag, _, other, gap, vocab, _, context in rows:
                    writer.writerow((sid, index, word, tag, other, gap, vocab, context))
                output = buffer.getvalue()
        if args.output:
            write(args.output, output)
        else:
            sys.stdout.write(output)
    except (OSError, UnicodeError, ValueError, csv.Error, EOFError, zlib.error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
