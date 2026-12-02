"""Compare two data-word recognizers or replay a concrete conversation."""
import argparse
from collections import deque
import json
import sys

from model import FormatError, load, pair, run, valid_word


def orbit(x, y):
    if x is None:
        return "empty" if y is None else "right"
    if y is None:
        return "left"
    return "shared" if x == y else "apart"


def options(x, y):
    held = list(dict.fromkeys(v for v in (x, y) if v is not None))
    fresh = next(v for v in ("a", "b", "c") if v not in held)
    return held + [fresh]


def compare(a, b):
    start = (a.start, b.start, "empty")
    queue = deque([(start, None, None)])
    parents = {start: None}
    while queue:
        key, x, y = queue.popleft()
        p, q, _ = key
        if (p in a.accept) != (q in b.accept):
            word = []
            while parents[key] is not None:
                key, event = parents[key]
                word.append(event)
            return {"format": "freshword/1", "result": "different", "word": word[::-1]}
        for tag in a.tags:
            for datum in options(x, y):
                pp, xx, _, _ = a.step(p, x, tag, datum)
                qq, yy, _, _ = b.step(q, y, tag, datum)
                target = (pp, qq, orbit(xx, yy))
                if target not in parents:
                    parents[target] = key, [tag, datum]
                    queue.append((target, xx, yy))
    return {"format": "freshword/1", "result": "equivalent",
            "relation": [list(key) for key in sorted(parents)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="op", required=True)
    for cmd in ("compare", "replay"):
        sub = subs.add_parser(cmd)
        sub.add_argument("left")
        sub.add_argument("right")
        if cmd == "replay":
            sub.add_argument("word", help="JSON array or a different-result certificate file")
    cli = parser.parse_args()
    try:
        a, b = pair(cli.left, cli.right)
        if cli.op == "compare":
            result = compare(a, b)
        else:
            word = load(cli.word)
            if isinstance(word, dict) and word.get("result") == "different":
                word = word.get("word")
            valid_word(word, a.tags)
            result = {"left": run(a, word), "right": run(b, word)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (FormatError, OSError, ValueError) as err:
        parser.exit(2, f"freshword: {err}\n")


if __name__ == "__main__":
    main()
