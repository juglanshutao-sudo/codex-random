"""Run from the project directory with python3 -B evidence/reproduce.py."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bar_loader import COLLAR, Session, catalog, change, next_layer, plan, read_session  # noqa: E402


def count_edits(a, b):
    edits = change(a, b)
    c = sum(m == COLLAR for _, m in edits)
    return len(edits) - c, c


def comparisons():
    session = read_session("examples/lookahead.json")
    variants, _ = catalog(session)
    old = session.sleeve(session.start)
    greedy = [old]
    for t in session.targets:
        greedy.append(min(variants[t], key=lambda s: (count_edits(greedy[-1], s), len(s), s)))

    def score(path):
        moves = [count_edits(a, b) for a, b in zip(path, path[1:])]
        return tuple(map(sum, zip(*moves)))

    combinations = list(product(*(variants[t] for t in session.targets)))
    exact = min(score((old,) + path) for path in combinations)
    r = plan(session)
    assert exact == (r["plate_pair_moves"], r["collar_pair_moves"]) == (4, 6)
    print(f"Lookahead / {len(combinations)} complete candidate paths")
    print(f"Fewest moves to each next target: {score(greedy)} (plate-pair, collar-pair moves)")
    print(f"Exhaustive series optimum: {exact}")
    for policy in ["free-choice","fewest-plates","heaviest-first"]:
        session.policy = policy
        report = plan(session)
        print(f"{policy}: {[a['left'] for a in report['attempts']]} / {report['plate_pair_moves']} plate-pair moves")

    session = read_session("examples/chart.json")
    for threshold in [0, 2000]:
        session.outside_max = threshold
        r = plan(session)
        print(f"Chart sequence, outside cutoff {threshold/1000:g} kg: {r['plate_pair_moves']} plate-pair, {r['collar_pair_moves']} collar-pair")

    # More ways to make each total expose the previous quadratic transition.
    session = Session.parse({"unit":"kg", "bar":20, "collar_each":0, "policy":"free-choice",
                             "inventory":[{"plate":i,"pairs":2} for i in range(1,10)],
                             "targets":[104,106]})
    layers, _ = catalog(session)
    a,b = (layers[t] for t in session.targets)
    start = session.sleeve(())
    costs = [count_edits(start, stack) for stack in a]
    direct = []
    for new in b:
        options = []
        for prev, base in zip(a,costs):
            p,c = count_edits(prev,new)
            options.append((p+base[0],c+base[1]))
        direct.append(min(options))
    _, indexed = next_layer(a,costs,b)
    assert direct == indexed
    # Count actual prefix lookups until first missing origin.
    origins = {s[:i] for s in a for i in range(len(s)+1)}
    queries = 0
    for stack in b:
        for i in range(len(stack)+1):
            queries += 1
            if stack[:i] not in origins:
                break
    builds = sum(len(s)+1 for s in a)
    print(f"Dense rack / {len(a)} origins, {len(b)} destinations")
    print(f"Direct: {len(a)*len(b)} ordered stack comparisons")
    print(f"Indexed: {builds} origin-prefix visits + {queries} destination-prefix visits")
    print(f"All {len(indexed)} destination costs agree; best: {min(indexed)}")


if __name__ == "__main__":
    comparisons()
