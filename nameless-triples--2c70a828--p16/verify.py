"""Replay a comparison certificate against the original graphs, without canonical search."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys

from nt_subset import parse


class InvalidCertificate(ValueError):
    pass


def read_graph(path):
    try:
        with path.open(encoding="utf-8") as stream:
            return parse(stream)
    except (ValueError, OSError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def nodes(rows):
    return sorted({term for s, _, o in rows for term in (s, o) if term.startswith("_:")})


def check_bijection(mapping, domain, codomain, path):
    if (not isinstance(mapping, dict) or set(mapping) != set(domain)
            or not all(isinstance(target, str) for target in mapping.values())
            or len(mapping) != len(codomain) or set(mapping.values()) != set(codomain)):
        raise InvalidCertificate(f"{path}: expected a complete bijection on the blank nodes")


def rename(row, mapping):
    s, p, o = row
    return (mapping[s] if s.startswith("_:") else s, p,
            mapping[o] if o.startswith("_:") else o)


def check_side(side, rows, identifiers, key):
    if not isinstance(side, dict):
        raise InvalidCertificate(f"missing {key} report")
    fixed = [f"_:c{i}" for i in range(len(identifiers))]
    mapping = side.get("mapping")
    check_bijection(mapping, identifiers, fixed, key + ".mapping")
    replay = sorted((" ".join(rename(row, mapping)) + " .", lines)
                    for row, lines in rows.items())
    text = "".join(line + "\n" for line, _ in replay)
    expected = {"status": "complete", "profile": "nameless-nt/1", "blank_nodes": len(identifiers),
                "triples": len(rows), "statements": sum(map(len, rows.values())),
                "canonical": text, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "source_lines": [lines for _, lines in replay]}
    for field, value in expected.items():
        # JSON comparison distinguishes booleans from integers in provenance arrays.
        if json.dumps(side.get(field), ensure_ascii=False) != json.dumps(value, ensure_ascii=False):
            raise InvalidCertificate(f"{key}.{field}: disagrees with replay from source")


def test_equivalence(rows, other, mapping):
    for row in rows:
        changed = rename(row, mapping)
        if changed not in other:
            return {"source_lines": rows[row], "source": " ".join(row) + " .",
                    "mapped_but_absent": " ".join(changed) + " ."}
    return None


def verify(report, left, right, budget):
    if not isinstance(report, dict) or report.get("profile") != "nameless-nt/1":
        raise InvalidCertificate("unsupported certificate profile")
    claim = report.get("status")
    if claim == "undecided":
        return {"status": "undecided", "reason": "report contains no equivalence decision"}
    if claim not in ("equivalent", "different"):
        raise InvalidCertificate("expected a compare report")
    a, b = nodes(left), nodes(right)
    check_side(report.get("left"), left, a, "left")
    check_side(report.get("right"), right, b, "right")
    if claim == "equivalent":
        mapping = report.get("left_to_right")
        check_bijection(mapping, a, b, "left_to_right")
        if len(left) != len(right):
            raise InvalidCertificate("distinct triple counts disagree")
        missing = test_equivalence(left, right, mapping)
        if missing:
            return {"status": "invalid", "reason": "witness maps outside right graph", **missing}
        if report["left"]["canonical"] != report["right"]["canonical"]:
            raise InvalidCertificate("two reported canonical texts differ in an equality claim")
        return {"status": "verified", "claim": claim, "method": "bijection replay",
                "matched_triples": len(left), "matched_blank_nodes": len(a)}
    if "left_to_right" in report:
        raise InvalidCertificate("different claim carries an unexpected equivalence witness")
    if len(left) != len(right) or len(a) != len(b):
        if report["left"]["canonical"] == report["right"]["canonical"]:
            raise InvalidCertificate("reported canonical texts coincide")
        return {"status": "verified", "claim": claim, "method": "cardinality",
                "triples": [len(left), len(right)], "blank_nodes": [len(a), len(b)]}
    tried = 0
    for permutation in itertools.permutations(b):
        if tried >= budget:
            return {"status": "undecided", "claim": claim, "method": "bijection enumeration",
                    "tried": tried, "budget": budget}
        mapping = dict(zip(a, permutation))
        tried += 1
        if test_equivalence(left, right, mapping) is None:
            return {"status": "invalid", "reason": "found an isomorphism", "tried": tried,
                    "counterexample": mapping}
    if report["left"]["canonical"] == report["right"]["canonical"]:
        raise InvalidCertificate("reported canonical texts coincide")
    return {"status": "verified", "claim": claim, "method": "bijection enumeration", "tried": tried}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--budget", type=int, default=10000, help="candidate bijections for inequality")
    args = parser.parse_args()
    if args.budget < 0:
        parser.error("--budget must be nonnegative")
    try:
        with args.report.open(encoding="utf-8") as stream:
            report = json.load(stream)
        result = verify(report, read_graph(args.left), read_graph(args.right), args.budget)
    except InvalidCertificate as exc:
        result = {"status": "invalid", "reason": str(exc)}
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
    return {"verified": 0, "invalid": 1, "undecided": 3}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
