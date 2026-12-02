"""Independent optimum replay. No solver imports, bitsets, fixed endpoints or symmetry cuts."""
import argparse
import json
from itertools import combinations
from pathlib import Path


def replay(order, length, family):
    """Search all increasing prefixes directly. If requested, keep all endpoint classes."""
    nodes = 0
    classes = set()
    cap = length if family else length - 1

    def extend(row, used):
        nonlocal nodes
        nodes += 1
        if len(row) == order:
            if row[-1] < length:
                raise ValueError(f"shorter ruler found: {list(row)}")
            mirror = tuple(length - x for x in reversed(row))
            classes.add(min(row, mirror))
            return
        seats_after_next = order - len(row) - 1
        for point in range(row[-1] + 1, cap - seats_after_next + 1):
            fresh = {point - a for a in row}
            if fresh.isdisjoint(used):
                extend((*row, point), used | fresh)

    if cap >= 0:
        extend((0,), set())
    return nodes, classes


def verify(doc):
    if type(doc) is not dict or doc.get("format") not in ("golomb-optimum/1", "golomb-family/1"):
        raise ValueError("unknown certificate format")
    family = doc["format"] == "golomb-family/1"
    payload = "representatives" if family else "marks"
    if set(doc) != {"format", "order", "length", payload}:
        raise ValueError("unexpected certificate structure")
    order, length = doc["order"], doc["length"]
    if type(order) is not int or not 1 <= order <= 10:
        raise ValueError("unsupported order")
    if type(length) is not int or not 0 <= length < 1 << (order - 1):
        raise ValueError("length outside constructive bound")
    rows = doc[payload] if family else [doc[payload]]
    if type(rows) is not list or not rows:
        raise ValueError("missing ruler witnesses")
    supplied = set()
    for marks in rows:
        if type(marks) is not list or len(marks) != order or any(type(x) is not int for x in marks):
            raise ValueError("marks must contain exactly order integers")
        if marks[0] != 0 or marks[-1] != length or any(a >= b for a, b in zip(marks, marks[1:])):
            raise ValueError("marks must increase from zero to claimed length")
        differences = [b - a for a, b in combinations(marks, 2)]
        if len(set(differences)) != len(differences):
            raise ValueError("repeated distance in claimed witness")
        row = tuple(marks)
        if family and (row in supplied or row > tuple(length - x for x in reversed(row))):
            raise ValueError("duplicate or noncanonical representative")
        supplied.add(row)
    nodes, actual = replay(order, length, family)
    if family and supplied != actual:
        raise ValueError(f"incomplete family; missing ruler {list(min(actual - supplied))}")
    result = {"verified": True, "order": order, "optimal_length": length,
              "excluded_lengths_through": length - 1, "prefixes_visited": nodes}
    if family:
        result["reflection_classes"] = len(actual)
    return result


def unique_members(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate certificate member: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.certificate.read_text(encoding="utf-8"), object_pairs_hook=unique_members))
    except (ValueError, OSError) as err:
        print(json.dumps({"verified": False, "error": str(err)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
