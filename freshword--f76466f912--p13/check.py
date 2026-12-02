"""Verify a certificate without importing the orbit search or its semantics."""
import argparse
from collections import deque
import json

from model import FormatError, load, name, pair, valid_word


# One concrete realization for each orbit. The third atom represents all
# values unequal to the at most two names currently observable by the pair.
REPS = {"empty": (None, None), "left": (0, None), "right": (None, 0),
        "shared": (0, 0), "apart": (0, 1)}


def delta(machine, state, register, tag, atom):
    table = machine.states[state][tag]
    target, act = table["same" if atom == register else "other"]
    if act == "store":
        register = atom
    if act == "clear":
        register = None
    return target, register


def advance(a, b, config, tag, atom):
    p, x, q, y = config
    pp, xx = delta(a, p, x, tag, atom)
    qq, yy = delta(b, q, y, tag, atom)
    return pp, xx, qq, yy


def disagree(a, b, config):
    return (config[0] in a.accept) != (config[2] in b.accept)


def class_of(x, y):
    if (x, y) == (None, None):
        return "empty"
    if None in (x, y):
        return "left" if y is None else "right"
    return "shared" if x == y else "apart"


def verify_different(a, b, word):
    valid_word(word, a.tags)
    start = (a.start, None, b.start, None)
    config = start
    for tag, atom in word:
        config = advance(a, b, config, tag, atom)
    if not disagree(a, b, config):
        raise FormatError("word does not separate the machines")
    # Enumerate a fixed three-atom concrete graph, independent of the solver's
    # state quotient and symbolic choice of fresh representative.
    search = deque([(start, 0)])
    visited = {start}
    while search:
        config, depth = search.popleft()
        if depth == len(word):
            break
        if disagree(a, b, config):
            raise FormatError(f"shorter separating word exists at length {depth}")
        if depth + 1 < len(word):
            for tag in a.tags:
                for atom in range(3):
                    succ = advance(a, b, config, tag, atom)
                    if succ not in visited:
                        visited.add(succ)
                        search.append((succ, depth + 1))
    return {"verified": "different", "shortest_length": len(word)}


def verify_equal(a, b, rel):
    if not isinstance(rel, list):
        raise FormatError("relation must be an array")
    rows = set()
    for row in rel:
        if (not isinstance(row, list) or len(row) != 3 or not all(map(name, row))
                or row[0] not in a.states or row[1] not in b.states or row[2] not in REPS):
            raise FormatError("invalid relation row")
        rows.add(tuple(row))
    if len(rows) != len(rel) or (a.start, b.start, "empty") not in rows:
        raise FormatError("duplicate rows or missing start")
    for p, q, kind in sorted(rows):
        x, y = REPS[kind]
        config = p, x, q, y
        if disagree(a, b, config):
            raise FormatError(f"different acceptance in {(p,q,kind)}")
        for tag in a.tags:
            for atom in range(3):
                pp, xx, qq, yy = advance(a, b, config, tag, atom)
                if (pp, qq, class_of(xx, yy)) not in rows:
                    raise FormatError(f"relation not closed at {(p,q,kind)} on {(tag,atom)}")
    return {"verified": "equivalent", "closed_orbits": len(rows)}


def verify(a, b, cert):
    if not isinstance(cert, dict) or cert.get("format") != "freshword/1":
        raise FormatError("unknown certificate format")
    if cert.get("result") == "different" and set(cert) == {"format", "result", "word"}:
        return verify_different(a, b, cert["word"])
    if cert.get("result") == "equivalent" and set(cert) == {"format", "result", "relation"}:
        return verify_equal(a, b, cert["relation"])
    raise FormatError("invalid certificate fields")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("left", "right", "certificate"):
        parser.add_argument(arg)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(*pair(args.left, args.right), load(args.certificate))))
    except (OSError, ValueError) as error:
        parser.exit(2, f"check: {error}\n")
