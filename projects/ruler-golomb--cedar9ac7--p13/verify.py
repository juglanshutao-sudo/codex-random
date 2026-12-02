"""Independent optimum replay. No solver imports, bitsets, fixed endpoints or symmetry cuts."""
import argparse
import json
from itertools import combinations
from pathlib import Path


def shorter(order, cap):
    """Enumerate all increasing prefixes within [0,cap] unless a valid ruler is found."""
    nodes = 0

    def extend(row, used):
        nonlocal nodes
        nodes += 1
        if len(row) == order:
            return list(row)
        seats_after_next = order - len(row) - 1
        for point in range(row[-1] + 1, cap - seats_after_next + 1):
            fresh = {point - a for a in row}
            if fresh.isdisjoint(used):
                found = extend((*row, point), used | fresh)
                if found is not None:
                    return found
        return None

    witness = extend((0,), set()) if cap >= 0 else None
    return witness, nodes


def verify(doc):
    if type(doc) is not dict or set(doc) != {"format", "order", "length", "marks"}:
        raise ValueError("unexpected certificate structure")
    if doc["format"] != "golomb-optimum/1":
        raise ValueError("unsupported certificate version")
    order, length, marks = doc["order"], doc["length"], doc["marks"]
    if type(order) is not int or not 1 <= order <= 9:
        raise ValueError("unsupported order")
    if type(length) is not int or not 0 <= length < 1 << (order - 1):
        raise ValueError("length outside constructive bound")
    if type(marks) is not list or len(marks) != order or any(type(x) is not int for x in marks):
        raise ValueError("marks must contain exactly order integers")
    if marks[0] != 0 or marks[-1] != length or any(a >= b for a, b in zip(marks, marks[1:])):
        raise ValueError("marks must increase from zero to claimed length")
    differences = [b - a for a, b in combinations(marks, 2)]
    if len(set(differences)) != len(differences):
        raise ValueError("repeated distance in claimed witness")
    better, nodes = shorter(order, length - 1)
    if better is not None:
        raise ValueError(f"shorter ruler found: {better}")
    return {"verified": True, "order": order, "optimal_length": length,
            "excluded_lengths_through": length - 1, "prefixes_visited": nodes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.certificate.read_text(encoding="utf-8")))
    except (ValueError, OSError) as err:
        print(json.dumps({"verified": False, "error": str(err)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
