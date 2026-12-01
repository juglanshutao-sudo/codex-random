"""Command-line workbench. All machine output can be piped or redirected."""
import argparse
from dataclasses import asdict
import itertools
import json
import sys

from .compare import compare
from .core import compose, run
from .graph import dot
from .language import load, serialize


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m desk", description="Subsequential finite-state transducer workbench")
    subs = parser.add_subparsers(dest="command", required=True)
    check = subs.add_parser("check", help="compile one source and count states/arcs")
    check.add_argument("source")
    graph = subs.add_parser("graph", help="write Graphviz DOT (pipe to dot -Tsvg)")
    graph.add_argument("source")
    execute = subs.add_parser("run", help="apply one machine to a literal string")
    execute.add_argument("source")
    execute.add_argument("word")
    execute.add_argument("--trace", action="store_true")
    build = subs.add_parser("compose", help="write a reusable product in the source language")
    verify = subs.add_parser("verify", help="compare a cascade with its product over finite words")
    diff = subs.add_parser("compare", help="decide exact equivalence or print a distinguishing input")
    for sub in (build, verify, diff):
        sub.add_argument("left")
        sub.add_argument("right")
    verify.add_argument("--alphabet", required=True, help="set of code points to enumerate")
    verify.add_argument("--depth", required=True, type=int, help="maximum word length (inclusive)")
    args = parser.parse_args(argv)
    if args.command in {"run", "check", "graph"}:
        machine = load(args.source)
        if args.command == "graph":
            print(dot(machine), end="")
            return 0
        if args.command == "run":
            result = run(machine, args.word, args.trace)
            data = asdict(result)
            if not args.trace:
                del data["trace"]
            emit(dict(accepted=result.output is not None, **data))
            return int(result.output is None)
        emit(dict(name=machine.name, start=machine.start, states=len(machine.arcs),
                  arcs=sum(map(len, machine.arcs.values())), finals=len(machine.finals)))
        return 0
    left, right = load(args.left), load(args.right)
    if args.command == "compare":
        result = compare(left, right)
        emit(asdict(result))
        return int(not result.equivalent)
    product, pairs = compose(left, right)
    if args.command == "compose":
        print(serialize(product, pairs), end="")
        return 0
    if args.depth < 0:
        parser.error("--depth must be nonnegative")
    alphabet = tuple(dict.fromkeys(args.alphabet))
    # Bound enumeration up front, before an accidental exponential run.
    total, level, characters = 1, 1, 0
    for length in range(1, args.depth + 1):
        level *= len(alphabet)
        total += level
        characters += length * level
        if characters > 5000000:
            parser.error("enumeration exceeds 5000000 input characters; reduce --depth or --alphabet")
        if total > 250000:
            parser.error("enumeration exceeds 250000 words; reduce --depth or --alphabet")
        if not level:
            break
    counts = dict(accepted=0, rejected=0)
    for size in range(args.depth + 1 if alphabet else 1):
        for letters in itertools.product(alphabet, repeat=size):
            word = "".join(letters)
            intermediate = run(left, word).output
            expected = None if intermediate is None else run(right, intermediate).output
            actual = run(product, word).output
            if expected != actual:
                emit(dict(input=word, middle=intermediate, cascade=expected, product=actual))
                return 1
            counts["accepted" if actual is not None else "rejected"] += 1
    emit(dict(depth=args.depth, alphabet="".join(alphabet), tested=total,
              **counts, reachable_pairs=len(pairs), mismatch=None))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
