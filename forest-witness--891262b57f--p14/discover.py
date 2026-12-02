"""Find a shortest ambiguous token sequence by scanner-guided breadth-first search."""
import argparse
import json
import sys
from pathlib import Path

from witness import InputError, ResourceLimit, grammar, parse_compiled


def extensions(parents):
    for prefix, terminals in parents:
        for terminal in terminals:
            yield prefix + [terminal]


def discover(document, max_length, candidate_limit=1000):
    compiled = grammar(document)
    if type(max_length) is not int or not 0 <= max_length <= 128:
        raise InputError("max_length must be an integer from 0 to 128")
    if type(candidate_limit) is not int or not 1 <= candidate_limit <= 100_000:
        raise InputError("candidate_limit must be an integer from 1 to 100000")
    proof = {"max_length": max_length, "candidate_limit": candidate_limit,
             "examined": 0, "ambiguity_free_through": -1, "layers": []}
    frontier = iter([[]])
    for length in range(max_length + 1):
        layer = {"length": length, "examined": 0, "accepted": 0,
                 "extensions_from_examined": 0, "complete": False}
        proof["layers"].append(layer)
        parents = []
        for prefix in frontier:
            if proof["examined"] >= candidate_limit:
                return dict(proof, status="budget_exhausted", next_unchecked=prefix)
            try:
                result = parse_compiled(compiled, prefix, diagnose=True, continuations=True)
            except ResourceLimit as exc:
                return dict(proof, status="parser_limit", next_unchecked=prefix, error=str(exc))
            proof["examined"] += 1
            layer["examined"] += 1
            layer["accepted"] += int(result["accepted"])
            terminals = result.pop("next_tokens")
            layer["extensions_from_examined"] += len(terminals)
            if result["ambiguous"]:
                return dict(proof, status="found", shortest_length=length, tokens=prefix,
                            analysis=result)
            if terminals:
                parents.append((prefix, terminals))
        layer["complete"] = True
        proof["ambiguity_free_through"] = length
        if not parents:
            return dict(proof, status="frontier_exhausted")
        if length == max_length:
            return dict(proof, status="length_bound", next_length=length + 1)
        frontier = extensions(parents)
    raise AssertionError("length bound must end a search")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grammar_file", help="UTF-8 JSON grammar")
    parser.add_argument("--max-length", type=int, required=True, help="inclusive token length")
    parser.add_argument("--limit", type=int, default=1000, help="total examined prefixes (default 1000)")
    args = parser.parse_args(argv)
    try:
        document = json.loads(Path(args.grammar_file).read_text(encoding="utf-8"))
        result = discover(document, args.max_length, args.limit)
    except (InputError, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] == "found":
        return 0
    if result["status"] in ("budget_exhausted", "parser_limit"):
        return 3
    return 1


if __name__ == "__main__":
    sys.exit(main())
