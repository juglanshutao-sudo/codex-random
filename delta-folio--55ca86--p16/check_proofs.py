"""Verify exported explanations against original events and rule text, without Engine or Stream."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from oracle import fixed_point
from rules import Program


def fact_pair(program, raw):
    if not isinstance(raw, (tuple, list)) or len(raw) != 2:
        raise ValueError("malformed fact")
    name, row = raw
    if not isinstance(name, str) or name not in program.arity:
        raise ValueError("unknown fact relation")
    if not isinstance(row, (tuple, list)) or len(row) != program.arity[name] or not all(isinstance(v, str) for v in row):
        raise ValueError("invalid fact values")
    return name, tuple(row)


def validate(program, cert, inputs, full_tables):
    """Check each rule application locally. Full recomputation also checks absence claims."""
    target = fact_pair(program, cert["target"])
    present = target[1] in full_tables[target[0]]
    if cert["present"] is not present or not isinstance(cert["nodes"], list):
        raise ValueError("membership claim disagrees with reference")
    proved = []
    for idx, node in enumerate(cert["nodes"]):
        fact = fact_pair(program, node["fact"])
        rule_id, refs = node["rule"], node["premises"]
        if type(rule_id) is not int or not 0 <= rule_id <= len(program.rules):
            raise ValueError("invalid rule number")
        if not isinstance(refs, list) or any(type(r) is not int or not 0 <= r < idx for r in refs):
            raise ValueError("premise must reference an earlier node")
        if rule_id == 0:
            if refs or fact[0] not in program.inputs or inputs.get(fact, 0) <= 0:
                raise ValueError("leaf is not an active input")
        else:
            rule = program.rules[rule_id - 1]
            if len(refs) != len(rule.body):
                raise ValueError("wrong premise count")
            binding = {}
            for atom, ref in zip(rule.body, refs):
                name, row = proved[ref]
                if name != atom.relation:
                    raise ValueError("wrong premise relation")
                for (isvar, term), value in zip(atom.terms, row):
                    required = binding.setdefault(term, value) if isvar else term
                    if required != value:
                        raise ValueError("inconsistent rule substitution")
            result = tuple(binding[t] if isvar else t for isvar, t in rule.head.terms)
            if fact != (rule.head.relation, result):
                raise ValueError("rule head does not derive this fact")
        proved.append(fact)
    if (present and (not proved or proved[-1] != target)) or (not present and proved):
        raise ValueError("invalid conclusion")


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate JSON field")
    return d


def event_history(program, path):
    # Standalone input replay; no access to incremental history or its indices.
    edits = defaultdict(Counter)
    frontier = 0

    for line, text in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        if not text.strip():
            continue
        try:
            obj = json.loads(text, object_pairs_hook=unique)
            if obj.keys() == {"frontier"}:
                f = obj["frontier"]
                if type(f) is not int or f < frontier:
                    raise ValueError("invalid frontier")
                frontier = f
                continue
            if obj.keys() != {"time", "signed_count", "relation", "row"}:
                raise ValueError("unexpected event schema")
            t, diff = obj["time"], obj["signed_count"]
            fact = fact_pair(program, [obj["relation"], obj["row"]])
            if type(t) is not int or t < frontier or type(diff) is not int or not diff or fact[0] not in program.inputs:
                raise ValueError("invalid update")
            edits[t][fact] += diff
        except (ValueError, AttributeError) as exc:
            raise ValueError(f"events line {line}: {exc}") from exc
    if any(t >= frontier for t in edits):
        raise ValueError("events contain unclosed updates")
    return frontier, edits


def verify_file(program, events, exported):
    frontier, edits = event_history(program, events)
    queries = defaultdict(list)
    for text in exported.read_text(encoding="utf8").splitlines():
        if not text.strip():
            continue
        obj = json.loads(text, object_pairs_hook=unique)
        if "explanation" in obj:
            cert = obj["explanation"]
            t = cert["as_of"]
            if type(t) is not int or not 0 <= t < frontier:
                raise ValueError("unsealed certificate time")
            queries[t].append(cert)
    if not queries:
        raise ValueError("file has no explanations")
    counts = Counter()
    checked, nodes = 0, 0
    for t in sorted(edits.keys() | queries.keys()):
        for fact, diff in edits.get(t, {}).items():
            counts[fact] += diff
            if counts[fact] < 0:
                raise ValueError(f"negative input count at {t}")
        if t in queries:
            tables, _ = fixed_point(program, counts)
            for cert in queries[t]:
                validate(program, cert, counts, tables)
                checked += 1
                nodes += len(cert["nodes"])
    return {"certificates": checked, "nodes": nodes, "closed_times_checked": len(queries), "valid": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ["rules", "events", "export"]:
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    try:
        result = verify_file(Program(args.rules.read_text()), args.events, args.export)
        print(json.dumps(result))
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"invalid export: {exc}\n")
