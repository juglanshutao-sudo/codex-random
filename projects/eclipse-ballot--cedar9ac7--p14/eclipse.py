#!/usr/bin/env python3
"""Eclipse Ballot: Schulze winning-votes tally and independently checkable beatpaths."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import sys


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def object_fields(items):
    data = {}
    for key, value in items:
        require(key not in data, f"duplicate JSON key: {key}")
        data[key] = value
    return data


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=object_fields)


def fingerprint(profile):
    raw = json.dumps(profile, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def fields(obj, keys, where):
    require(isinstance(obj, dict) and set(obj) == set(keys), f"{where}: expected fields {', '.join(keys)}")


def candidate_index(value, names, where):
    require(isinstance(value, str) and value in names, f"{where}: unknown candidate {value!r}")
    return names[value]


def compare_ballot(ballot, names, policy):
    require(isinstance(ballot, dict), "expected ballot object")
    use_tiers = "ranks" in ballot
    key = "ranks" if use_tiers else "pairs"
    keys = ["weight", key]
    if not use_tiers and "listed" in ballot:
        keys.append("listed")
    fields(ballot, keys, "ballot")
    weight = ballot["weight"]
    require(type(weight) is int and weight > 0, "weight must be a positive integer")
    groups = ballot[key]
    require(isinstance(groups, list), f"{key} must be an array")
    listed = set()
    strict = set()
    if use_tiers:
        for group in groups:
            require(isinstance(group, list) and group, "rank must be a nonempty array")
            indexes = [candidate_index(name, names, "rank") for name in group]
            tier = set(indexes)
            require(len(tier) == len(indexes) and tier.isdisjoint(listed), "repeated candidate in ranks")
            strict.update((a, b) for a in listed for b in tier)
            listed.update(tier)
    else:
        followers = {}
        for pair in groups:
            require(isinstance(pair, list) and len(pair) == 2, "pair must contain two names")
            a, b = [candidate_index(name, names, "pair") for name in pair]
            followers.setdefault(a, set()).add(b)
            listed.update((a, b))
        if "listed" in ballot:
            declared = ballot["listed"]
            require(isinstance(declared, list), "listed must be an array")
            declared_set = {candidate_index(name, names, "listed") for name in declared}
            require(len(declared_set) == len(declared), "repeated candidate in listed")
            require(listed <= declared_set, "listed must include every pair endpoint")
            listed = declared_set
        for start in listed:
            seen = set()
            pending = list(followers.get(start, ()))
            while pending:
                other = pending.pop()
                if other not in seen:
                    seen.add(other)
                    pending.extend(followers.get(other, ()))
            require(start not in seen, "cycle in strict preferences")
            strict.update((start, end) for end in seen)
    if policy == "last":
        omitted = set(names.values()) - listed
        strict.update((a, b) for a in listed for b in omitted)
    return weight, strict, listed


def square(size):
    return [[0] * size for _ in range(size)]


def layout(profile):
    fields(profile, ["candidates", "unranked", "ballots"], "profile")
    names = profile["candidates"]
    require(isinstance(names, list) and names, "candidates must be a nonempty array")
    require(all(isinstance(s, str) and s and s == s.strip() and s.isprintable() for s in names),
            "candidate names must be printable, nonempty strings without surrounding spaces")
    require(len(set(names)) == len(names), "duplicate candidate name")
    index = {name: i for i, name in enumerate(names)}
    policy = profile["unranked"]
    require(policy in ("last", "abstain"), "unranked must be last or abstain")
    require(isinstance(profile["ballots"], list), "ballots must be an array")
    return index


def rows(profile, index):
    for number, ballot in enumerate(profile["ballots"], 1):
        try:
            weight, strict, listed = compare_ballot(ballot, index, profile["unranked"])
        except Invalid as error:
            raise Invalid(f"ballot {number}: {error}") from error
        yield number, ballot, weight, strict, listed


def count(profile):
    index = layout(profile)
    tally = square(len(index))
    total = 0
    for _, _, weight, strict, _ in rows(profile, index):
        total += weight
        for a, b in strict:
            tally[a][b] += weight
    return total, tally


def ledger(profile, left, right):
    index = layout(profile)
    a, b = candidate_index(left, index, "from"), candidate_index(right, index, "to")
    require(a != b, "choose two distinct registered candidates")
    records = []
    sums = {"forward": 0, "reverse": 0, "none": 0}
    for number, ballot, weight, strict, listed in rows(profile, index):
        outcome = "none"
        if (a, b) in strict:
            outcome = "forward"
        elif (b, a) in strict:
            outcome = "reverse"
        if a not in listed or b not in listed:
            if profile["unranked"] == "abstain":
                basis = "unranked-abstention"
            elif a not in listed and b not in listed:
                basis = "unranked-tied-last"
            else:
                basis = "listed-over-unranked"
        elif "ranks" in ballot:
            basis = "tied-rank" if outcome == "none" else "rank-order"
        elif outcome == "none":
            basis = "incomparable"
        else:
            pair = [left, right] if outcome == "forward" else [right, left]
            basis = "stated-pair" if pair in ballot["pairs"] else "transitive-pair"
        sums[outcome] += weight
        records.append({"ballot": number, "weight": weight, "direction": outcome, "basis": basis})
    return {"from": left, "to": right, "unranked": profile["unranked"],
            "totals": sums, "ballots": records}


def majority(tally):
    return [[value if value > tally[j][i] else 0 for j, value in enumerate(row)]
            for i, row in enumerate(tally)]


def strongest(edges):
    best = [row[:] for row in edges]
    for k, via in enumerate(best):
        for i, row in enumerate(best):
            first = row[k]
            if first == 0:
                continue
            for j, second in enumerate(via):
                if i != j:
                    row[j] = max(row[j], min(first, second))
    return best


def rank_layers(names, best):
    remaining = list(range(len(names)))
    layers = []
    while remaining:
        unbeaten = [i for i in remaining if all(best[i][j] >= best[j][i] for j in remaining)]
        require(unbeaten, "inconsistent strict defeat relation")
        layers.append([names[i] for i in unbeaten])
        remaining = [i for i in remaining if i not in unbeaten]
    return layers


def traverse(edges, start, minimum):
    parents = {start: None}
    queue = deque([start])
    while queue:
        i = queue.popleft()
        for j, weight in enumerate(edges[i]):
            if weight >= minimum and j not in parents:
                parents[j] = i
                queue.append(j)
    return parents


def direction(names, edges, start, end, strength):
    path = []
    if strength:
        parents = traverse(edges, start, strength)
        current = end
        while current is not None:
            path.append(current)
            current = parents[current]
        path.reverse()
    side = sorted(traverse(edges, start, strength + 1))
    return {"from": names[start], "to": names[end], "strength": strength,
            "path": [names[i] for i in path],
            "edge_strengths": [edges[a][b] for a, b in zip(path, path[1:])],
            "source_side": [names[i] for i in side]}


def result_of(first, second):
    if first["strength"] == second["strength"]:
        return "tie"
    return "forward" if first["strength"] > second["strength"] else "reverse"


def proof(profile, edges, best, a, b):
    names = profile["candidates"]
    require(a in names and b in names and a != b, "choose two distinct registered candidates")
    i, j = names.index(a), names.index(b)
    first = direction(names, edges, i, j, best[i][j])
    second = direction(names, edges, j, i, best[j][i])
    return {"format": "eclipse-pair-v1", "profile_sha256": fingerprint(profile),
            "forward": first, "reverse": second, "result": result_of(first, second)}


def check_direction(names, edges, record):
    fields(record, ["from", "to", "strength", "path", "edge_strengths", "source_side"], "certificate direction")
    index = {name: i for i, name in enumerate(names)}
    start = candidate_index(record["from"], index, "from")
    end = candidate_index(record["to"], index, "to")
    require(start != end, "identical endpoints")
    strength = record["strength"]
    require(type(strength) is int and strength >= 0, "invalid strength")
    for key in ("path", "source_side", "edge_strengths"):
        require(isinstance(record[key], list), f"{key} must be an array")
    path = [candidate_index(x, index, "path") for x in record["path"]]
    if strength:
        require(path and path[0] == start and path[-1] == end and len(set(path)) == len(path),
                "wrong path endpoints or repeated vertex")
    else:
        require(not path, "zero strength requires empty path")
    weights = [edges[a][b] for a, b in zip(path, path[1:])]
    require(all(type(x) is int for x in record["edge_strengths"]) and
            weights == record["edge_strengths"] and min(weights, default=0) == strength,
            "path edge weight or bottleneck mismatch")
    side = {candidate_index(x, index, "source_side") for x in record["source_side"]}
    require(len(side) == len(record["source_side"]) and start in side and end not in side,
            "cut does not separate the endpoints")
    require(all(weight <= strength for i in side for j, weight in enumerate(edges[i]) if j not in side),
            "a stronger arc crosses the cut")


def check(profile, edges, cert):
    fields(cert, ["format", "profile_sha256", "forward", "reverse", "result"], "certificate")
    require(cert["format"] == "eclipse-pair-v1" and cert["profile_sha256"] == fingerprint(profile),
            "certificate format or profile digest mismatch")
    first, second = cert["forward"], cert["reverse"]
    check_direction(profile["candidates"], edges, first)
    check_direction(profile["candidates"], edges, second)
    require((first["from"], first["to"]) == (second["to"], second["from"]), "directions do not reverse")
    require(cert["result"] == result_of(first, second), "pair result mismatch")


def report(profile, total, tally, edges, best):
    names = profile["candidates"]
    layers = rank_layers(names, best)
    return {"candidates": names, "weight": total, "unranked": profile["unranked"], "pairwise": tally,
            "winning_votes": edges, "strongest": best, "winners": layers[0], "layers": layers}


def print_table(title, names, rows):
    print(title)
    print("row/col\t" + "\t".join(names))
    for name, row in zip(names, rows):
        print(name + "\t" + "\t".join(map(str, row)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    tally_cmd = commands.add_parser("tally", help="summarize all direct and strongest comparisons")
    tally_cmd.add_argument("profile")
    tally_cmd.add_argument("--json", action="store_true")
    prove = commands.add_parser("prove", help="emit a two-direction path and cut certificate")
    prove.add_argument("profile")
    prove.add_argument("from_name")
    prove.add_argument("to_name")
    trace = commands.add_parser("ledger", help="trace the contribution of every ballot group to one direct duel")
    trace.add_argument("profile")
    trace.add_argument("from_name")
    trace.add_argument("to_name")
    verify = commands.add_parser("check", help="validate a saved pair certificate against the ballots")
    verify.add_argument("profile")
    verify.add_argument("certificate")
    args = parser.parse_args()
    try:
        profile = read_json(args.profile)
        if args.cmd == "ledger":
            print(json.dumps(ledger(profile, args.from_name, args.to_name), ensure_ascii=False, indent=2))
            return 0
        total, tally = count(profile)
        edges = majority(tally)
        if args.cmd == "check":
            cert = read_json(args.certificate)
            check(profile, edges, cert)
            print("verified", cert["forward"]["from"], cert["forward"]["to"], cert["result"])
            return 0
        best = strongest(edges)
        if args.cmd == "prove":
            data = proof(profile, edges, best, args.from_name, args.to_name)
        else:
            data = report(profile, total, tally, edges, best)
            if not args.json:
                print("Winners:", ", ".join(data["winners"]))
                print("Undominated layers:", " / ".join(", ".join(layer) for layer in data["layers"]))
                print(f"Ballot weight: {total} | Unranked: {profile['unranked']} | Strength: winning votes")
                for title in ("pairwise", "winning_votes", "strongest"):
                    print_table(title, data["candidates"], data[title])
                return 0
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError) as error:
        print(f"eclipse: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
