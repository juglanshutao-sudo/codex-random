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


def verify_different(a, b, word, budget):
    valid_word(word, a.tags)
    if budget is not None and len({atom for _, atom in word}) > budget:
        raise FormatError("word exceeds its data-name budget")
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
                for atom in range(budget or 3):
                    succ = advance(a, b, config, tag, atom)
                    if succ not in visited:
                        visited.add(succ)
                        search.append((succ, depth + 1))
    return {"verified": "different", "shortest_length": len(word)}


def verify_equal(a, b, rel, budget):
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
        if budget == 1 and kind == "apart":
            raise FormatError("apart orbit is impossible with one name")
        config = p, x, q, y
        if disagree(a, b, config):
            raise FormatError(f"different acceptance in {(p,q,kind)}")
        for tag in a.tags:
            for atom in range(budget or 3):
                pp, xx, qq, yy = advance(a, b, config, tag, atom)
                if (pp, qq, class_of(xx, yy)) not in rows:
                    raise FormatError(f"relation not closed at {(p,q,kind)} on {(tag,atom)}")
    return {"verified": "equivalent", "closed_orbits": len(rows)}


def verify_case(a, b, cert):
    if not isinstance(cert, dict):
        raise FormatError("certificate must be an object")
    fields = {"format", "result"}
    budget = None
    if cert.get("format") == "freshword/budget/1":
        budget = cert.get("budget")
        if type(budget) is not int or budget not in (1, 2, 3):
            raise FormatError("name budget must be 1, 2 or 3")
        fields.add("budget")
    elif cert.get("format") != "freshword/1":
        raise FormatError("unknown certificate format")
    if cert.get("result") == "different" and set(cert) == fields | {"word"}:
        return verify_different(a, b, cert["word"], budget)
    if cert.get("result") == "equivalent" and set(cert) == fields | {"relation"}:
        return verify_equal(a, b, cert["relation"], budget)
    raise FormatError("invalid certificate fields")


def verify(a, b, cert):
    if not isinstance(cert, dict) or cert.get("format") != "freshword/profile/1":
        return verify_case(a, b, cert)
    if set(cert) != {"format", "cases", "optimum"}:
        raise FormatError("invalid profile fields")
    cases = cert["cases"]
    if not isinstance(cases, list) or len(cases) != 3:
        raise FormatError("profile must include all three budgets")
    alternatives = []
    checks = []
    for k, case in enumerate(cases, 1):
        if (not isinstance(case, dict) or case.get("format") != "freshword/budget/1"
                or case.get("budget") != k):
            raise FormatError("wrong certificate for this budget")
        check = verify_case(a, b, case)
        checks.append(check)
        if "shortest_length" in check:
            steps = check["shortest_length"]
            alternatives.append((k if steps else 0, steps))
    optimum = None
    if alternatives:
        f, sf = min(alternatives)
        s, ns = min((s, k) for k, s in alternatives)
        optimum = {"fewest_names": f, "steps_at_fewest": sf, "shortest_steps": s,
                   "names_for_shortest": ns}
    # JSON comparison also rejects e.g. true being used as the integer 1.
    if json.dumps(cert["optimum"], sort_keys=True) != json.dumps(optimum, sort_keys=True):
        raise FormatError("claimed optimum does not follow from the budget proofs")
    return {"verified": "profile", "budgets": checks, "optimum": optimum}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("left", "right", "certificate"):
        parser.add_argument(arg)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(*pair(args.left, args.right), load(args.certificate))))
    except (OSError, ValueError) as error:
        parser.exit(2, f"check: {error}\n")
