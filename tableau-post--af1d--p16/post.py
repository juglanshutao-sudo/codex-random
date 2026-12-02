"""Offline CLI for saving, recovering and inspecting word RSK pairs."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

from knuth import compare
from tableau import InvalidInput, certificate, forward, reverse


FORMAT = "tableau-post/1"


def render(value):
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise InvalidInput(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def read_json(source, inline=None):
    if inline is None:
        inline = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    return json.loads(inline, object_pairs_hook=unique_keys)


def save(value, destination):
    data = render(value) + "\n"
    if destination == "-":
        sys.stdout.write(data)
        return
    path = Path(destination)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False,
                                         encoding="utf-8") as stream:
            tmp = Path(stream.name)
            stream.write(data)
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def read_pair(doc):
    if not isinstance(doc, dict) or not {"P", "Q"} <= doc.keys():
        raise InvalidInput("expected an object containing P and Q arrays")
    if doc.keys() == {"P", "Q"}:
        return doc["P"], doc["Q"], False
    if doc.keys() != {"format", "P", "Q", "certificate"} or doc["format"] != FORMAT:
        raise InvalidInput("expected a raw {P,Q} pair or a complete tableau-post/1 record")
    return doc["P"], doc["Q"], True


def check_saved_certificate(word, expected, supplied):
    if not isinstance(supplied, dict) or supplied.keys() != expected.keys():
        raise InvalidInput("certificate: missing or unknown fields")
    for field in ("shape", "growth_cells"):
        # JSON booleans and floats compare equal to some Python integers.
        if render(expected[field]) != render(supplied[field]):
            raise InvalidInput(f"certificate.{field}: disagrees with the recovered pair")

    for field, weak in (("weakly_increasing_positions", True),
                        ("strictly_decreasing_positions", False)):
        positions = supplied[field]
        if not isinstance(positions, list) or len(positions) != len(expected[field]):
            raise InvalidInput(f"certificate.{field}: expected {len(expected[field])} positions")
        previous = 0
        for i in positions:
            if type(i) is not int or not previous < i <= len(word):
                raise InvalidInput(f"certificate.{field}: expected increasing, in-range integer positions")
            if previous:
                left, right = word[previous-1], word[i-1]
                if (weak and left > right) or (not weak and left <= right):
                    raise InvalidInput(f"certificate.{field}: selected symbols violate the ordering")
            previous = i


def trace_event(event, p, q):
    print(render(event), file=sys.stderr)


def display_table(name, table):
    print(name)
    if not table:
        print("  (empty)")
        return
    labels = [[render(value) for value in row] for row in table]
    widths = list(map(len, labels[0]))
    for row in labels[1:]:
        for i, label in enumerate(row):
            widths[i] = max(widths[i], len(label))
    for row in labels:
        print("  " + "  ".join(cell.rjust(widths[i]) for i, cell in enumerate(row)))


def inspect_step(word, p, q, count, backward):
    total = len(word)
    count = total if count is None else count
    if not 0 <= count <= total:
        raise InvalidInput(f"step must be between 0 and {total} operations")
    remaining = total - count if backward else count
    direction = "remove" if backward else "insert"
    print(f"{direction}  {count}/{total} operations    prefix length {remaining}")

    def show(event, now_p, now_q):
        if event["step"] != (remaining+1 if backward else count):
            return
        print(f"word position {event['step']}    symbol {render(event['symbol'])}")
        print("cell       before -> after")
        for row, col, before, after in event["route"]:
            left = "empty" if before is None else render(before)
            right = "empty" if after is None else render(after)
            print(f"({row},{col})      {left} -> {right}")
        print(f"shape  {render(event['shape'])}")
        display_table("P   insertion", now_p)
        display_table("Q   recording", now_q)

    if not count:
        print(f"shape  {render(list(map(len, p)) if backward else [])}")
        display_table("P   insertion", p if backward else [])
        display_table("Q   recording", q if backward else [])
    elif backward:
        reverse(p, q, show)
    else:
        forward(word[:count], show)


def cli():
    parser = argparse.ArgumentParser(description="Tableau Post | Reversible RSK for words")
    subs = parser.add_subparsers(dest="command", required=True)
    fwd = subs.add_parser("forward", help="encode a JSON word array as a certified pair")
    fwd.add_argument("source", nargs="?", help="word JSON file, or - for stdin (default)")
    fwd.add_argument("--word", help="supply the JSON word array inline")
    rev = subs.add_parser("reverse", help="decode a saved or hand-written {P,Q} pair")
    see = subs.add_parser("inspect", help="display the two tables and route at a chosen step")
    check = subs.add_parser("verify", help="validate the pair, growth certificate and replay")
    for action in (rev, see, check):
        action.add_argument("source", nargs="?", default="-", help="pair JSON file, or - for stdin")
    for action in (fwd, rev):
        action.add_argument("-o", "--output", default="-", help="write JSON atomically to this file")
        action.add_argument("--trace", action="store_true", help="emit one JSON move per line to stderr")
    see.add_argument("--step", type=int, help="number of operations applied (default: all)")
    see.add_argument("--backward", action="store_true", help="start at the pair and remove cells")
    check.add_argument("--expect", metavar="WORD_FILE", help="also compare the recovered word with this JSON file")
    knuth = subs.add_parser("knuth", help="compare words and optionally produce local Knuth moves")
    knuth.add_argument("left", help="left word JSON file, or - for stdin")
    knuth.add_argument("right", help="right word JSON file, or - for stdin")
    knuth.add_argument("--moves", action="store_true", help="include a chain of three-letter rewrites")
    knuth.add_argument("-o", "--output", default="-", help="write the comparison as JSON")
    args = parser.parse_args()
    if args.command == "knuth":
        if args.left == args.right == "-":
            parser.error("only one input may use stdin")
        save(compare(read_json(args.left), read_json(args.right), args.moves), args.output)
        return
    if args.command == "forward":
        if args.source is not None and args.word is not None:
            parser.error("choose a source file or --word")
        word = read_json(args.source or "-", args.word)
        p, q = forward(word, trace_event if args.trace else None)
        save({"format": FORMAT, "P": p, "Q": q, "certificate": certificate(word, p, q)}, args.output)
        return
    if args.command == "verify" and args.expect == "-" and args.source == "-":
        parser.error("only one input may use stdin")
    doc = read_json(args.source)
    p, q, has_certificate = read_pair(doc)
    word = reverse(p, q)
    if has_certificate:
        check_saved_certificate(word, certificate(word, p, q), doc["certificate"])
    if args.command == "reverse":
        if args.trace:
            reverse(p, q, trace_event)
        save(word, args.output)
    elif args.command == "verify":
        if forward(word) != (p, q):
            raise InvalidInput("reinsertion disagrees with the supplied tableaux")
        if args.expect is not None:
            expected_word = read_json(args.expect)
            if render(expected_word) != render(word):
                raise InvalidInput("recovered word differs from the expected word")
        print(render({"valid": True, "length": len(word), "shape": list(map(len, p)),
                      "saved_certificate_checked": has_certificate, "word_compared": args.expect is not None}))
    else:
        inspect_step(word, p, q, args.step, args.backward)


if __name__ == "__main__":
    try:
        cli()
    except (OSError, ValueError, UnicodeError, RecursionError) as error:
        print(f"tableau-post: {error}", file=sys.stderr)
        sys.exit(2)
