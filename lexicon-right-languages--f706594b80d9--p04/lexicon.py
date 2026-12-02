"""Build, query and audit UTF-8 dictionary indexes."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from automata import Index, encode, minimal, trie, word_file
from oracle import audit
from study import corpus

EXAMPLES = Path(__file__).resolve().parent / "examples"


def build(source, output):
    if output.exists():
        raise ValueError(f"choose a new output directory: {output}")
    with TemporaryDirectory(dir=output.parent) as tmp:
        pair = Path(tmp) / "pair"
        pair.mkdir()
        # Snapshot input once so both builders consume identical records.
        words = list(word_file(source))
        for name, builder in (("trie", trie), ("dfa", minimal)):
            path = pair / (name + ".lxr")
            path.write_bytes(encode(builder(words)))
            graph = Index(path.read_bytes())
            print(f"{name:4s}  {len(graph.nodes):6} states  {graph.edge_count:6} edges  {path.stat().st_size:7} bytes")
        pair.rename(output)


def query(index_path, queries):
    index = Index(index_path.read_bytes())
    for word in word_file(queries):
        print(json.dumps({"word": word.decode(), "present": index.contains(word)}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("demo", help="build, audit and query the included example")
    make = commands.add_parser("build", help="write trie.lxr and dfa.lxr in a new directory")
    make.add_argument("words", type=Path)
    make.add_argument("output", type=Path)
    lookup = commands.add_parser("query", help="one JSON result for each query line")
    lookup.add_argument("index", type=Path)
    lookup.add_argument("queries", type=Path)
    check = commands.add_parser("audit", help="compare all accepted strings against a word file")
    check.add_argument("index", type=Path)
    check.add_argument("words", type=Path)
    check.add_argument("--minimal", action="store_true", help="also check all right languages")
    generate = commands.add_parser("generate", help="write a sorted synthetic corpus to stdout")
    for flag, default in (("seed", 11), ("stems", 96), ("slots", 6), ("families", 8), ("shuffle", 0)):
        generate.add_argument("--" + flag, type=int, default=default)
    generate.add_argument("--density", choices=["dense", "spread"], default="dense")
    args = parser.parse_args()
    if args.action == "build":
        build(args.words, args.output)
    elif args.action == "query":
        query(args.index, args.queries)
    elif args.action == "audit":
        graph = Index(args.index.read_bytes())
        count = audit(graph, word_file(args.words), args.minimal)
        print(f"Verified {count} distinct words and {len(graph.nodes)} reachable states.")
    elif args.action == "generate":
        words, _ = corpus(args.stems, args.slots, args.families, args.seed, args.shuffle, args.density)
        for word in words:
            sys.stdout.buffer.write(word + b"\n")
    else:
        words = EXAMPLES / "words.txt"
        with TemporaryDirectory() as tmp:
            pair = Path(tmp) / "index"
            build(words, pair)
            for name in ("trie", "dfa"):
                graph = Index((pair / (name + ".lxr")).read_bytes())
                count = audit(graph, word_file(words), name == "dfa")
                print(f"{name} verified against all {count} distinct input words")
            query(pair / "dfa.lxr", EXAMPLES / "queries.txt")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"lexicon: {exc}")
