"""Reference oracle: ballot linear extensions + exhaustive simple paths on small profiles."""
from collections import Counter
import itertools
import json
from pathlib import Path
import random
from eclipse import count, majority, strongest, rank_layers, proof, check

ROOT = Path(__file__).resolve().parent


def explicit_relations(ballot):
    """Determine forced strict preferences independently from the production transitive closure."""
    if "ranks" in ballot:
        rank = {name: level for level, group in enumerate(ballot["ranks"]) for name in group}
        forced = {(a, b) for a in rank for b in rank if rank[a] < rank[b]}
        return set(rank), forced
    pairs = ballot["pairs"]
    listed = set(ballot.get("listed", itertools.chain.from_iterable(pairs)))
    extensions = [p for p in itertools.permutations(listed) if all(p.index(a) < p.index(b) for a, b in pairs)]
    assert extensions
    forced = {(a, b) for a, b in itertools.permutations(listed, 2)
              if all(p.index(a) < p.index(b) for p in extensions)}
    return listed, forced


def oracle(profile):
    names = profile["candidates"]
    votes = Counter()
    for ballot in profile["ballots"]:
        listed, forced = explicit_relations(ballot)
        for a, b in itertools.permutations(names, 2):
            implicit = profile["unranked"] == "last" and a in listed and b not in listed
            if (a, b) in forced or implicit:
                votes[a, b] += ballot["weight"]
    best = Counter()
    for a, b in itertools.permutations(names, 2):
        other = [x for x in names if x != a and x != b]
        for length in range(len(other) + 1):
            for middle in itertools.permutations(other, length):
                path = (a, *middle, b)
                steps = [(votes[x, y], votes[y, x]) for x, y in zip(path, path[1:])]
                if all(forward > reverse for forward, reverse in steps):
                    best[a, b] = max(best[a, b], min(forward for forward, reverse in steps))
    winners = {x for x in names if not any(best[y, x] > best[x, y] for y in names)}
    def matrix(counts):
        return [[counts[a, b] for b in names] for a in names]
    return matrix(votes), matrix(best), winners


def compare(profile, inspect_proofs=False):
    expected, expected_best, winners = oracle(profile)
    names = profile["candidates"]
    _, direct = count(profile)
    assert expected == direct
    edges = majority(direct)
    best = strongest(edges)
    assert best == expected_best
    assert set(rank_layers(names, best)[0]) == winners
    if inspect_proofs:
        for a, b in itertools.combinations(names, 2):
            check(profile, edges, proof(profile, edges, best, a, b))


def profiles():
    source = random.Random(140927)
    for _ in range(160):
        names = list("ABCDE")[:source.randint(1, 5)]
        ballots = []
        for _ in range(source.randint(0, 8)):
            listed = source.sample(names, source.randint(0, len(names)))
            weight = source.choice([1, 3, 7, 2**65 + 1])
            if source.randrange(2):
                pairs = [[a, b] for a, b in itertools.combinations(listed, 2) if source.randrange(2)]
                ballot = {"weight": weight, "pairs": pairs}
                if source.randrange(2):
                    ballot["listed"] = listed
                ballots.append(ballot)
            else:
                groups = []
                for name in listed:
                    if groups and source.randrange(3) == 0:
                        groups[-1].append(name)
                    else:
                        groups.append([name])
                ballots.append({"weight": weight, "ranks": groups})
        for policy in ("last", "abstain"):
            yield {"candidates": names, "unranked": policy, "ballots": ballots}


def main():
    names = list("ABC")
    orders = list(itertools.permutations(names))
    strict_count = 0
    for weights in itertools.product(range(3), repeat=6):
        ballots = [{"weight": w, "ranks": [[x] for x in order]}
                   for w, order in zip(weights, orders) if w]
        compare({"candidates": names, "unranked": "last", "ballots": ballots})
        strict_count += 1
    print(f"{strict_count} complete three-candidate profiles, every ranking weighted 0..2: PASS")
    partial_count = 0
    for profile in profiles():
        compare(profile, True)
        partial_count += 1
    print(f"{partial_count} seed=140927 rank/DAG profiles under both policies, all pair certificates: PASS")
    classic = json.loads((ROOT / "examples/classic45.json").read_text())
    paper = json.loads((ROOT / "examples/paper9.json").read_text())
    for profile in [classic, paper]:
        compare(profile, True)
    tally, best, winners = oracle(classic)
    assert winners == {"E"} and tally[0][1] == 20 and tally[1][0] == 25
    assert best == [[0,28,28,30,24],[25,0,28,33,24],[25,29,0,29,24],[25,28,28,0,24],[25,28,28,31,0]]
    assert oracle(paper)[0] == [[0,5,5,3],[4,0,7,5],[4,2,0,5],[6,4,4,0]]
    assert oracle(paper)[2] == {"B", "D"}
    print("45-voter 5x5 strongest matrix and 9-voter paper matrix/co-winners: PASS")


if __name__ == "__main__":
    main()
