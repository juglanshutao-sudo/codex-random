"""Compare two data-word recognizers or replay a concrete conversation."""
import argparse
from collections import deque
import json

from check import verify

from model import FormatError, load, pair, run, valid_word


def orbit(x, y):
    if x is None:
        return "empty" if y is None else "right"
    if y is None:
        return "left"
    return "shared" if x == y else "apart"


def options(x, y, budget):
    held = list(dict.fromkeys(v for v in (x, y) if v is not None))
    for v in ("a", "b", "c")[:budget]:
        if v not in held:
            return held + [v]
    return held


def compare(a, b, budget=3):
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
            for datum in options(x, y, budget):
                pp, xx, _, _ = a.step(p, x, tag, datum)
                qq, yy, _, _ = b.step(q, y, tag, datum)
                target = (pp, qq, orbit(xx, yy))
                if target not in parents:
                    parents[target] = key, [tag, datum]
                    queue.append((target, xx, yy))
    return {"format": "freshword/1", "result": "equivalent",
            "relation": [list(key) for key in sorted(parents)]}


def profile(a, b):
    cases = []
    for k in (1, 2, 3):
        cert = compare(a, b, k)
        cert.update({"format": "freshword/budget/1", "budget": k})
        cases.append(cert)
    lengths = [(c["budget"], len(c["word"])) for c in cases if c["result"] == "different"]
    optimum = None
    if lengths:
        fewest, steps_at_fewest = lengths[0]
        shortest = lengths[-1][1]
        quickest_budget = next(k for k, n in lengths if n == shortest)
        optimum = {"fewest_names": 0 if steps_at_fewest == 0 else fewest,
                   "steps_at_fewest": steps_at_fewest, "shortest_steps": shortest,
                   "names_for_shortest": 0 if shortest == 0 else quickest_budget}
    return {"format": "freshword/profile/1", "cases": cases, "optimum": optimum}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="op", required=True)
    for cmd in ("compare", "profile", "replay"):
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
        elif cli.op == "profile":
            result = profile(a, b)
        else:
            word = load(cli.word)
            if isinstance(word, dict):
                verify(a, b, word)
                if word.get("result") != "different":
                    raise FormatError("an equivalence certificate has no word to replay")
                word = word["word"]
            valid_word(word, a.tags)
            result = {"left": run(a, word), "right": run(b, word)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (FormatError, OSError, ValueError) as err:
        parser.exit(2, f"freshword: {err}\n")


if __name__ == "__main__":
    main()
