"""Cross-check State Lens against complete short-word observations on small tables."""
from itertools import chain, combinations, product
import random

from state_lens import compare, minimize


def words(symbols, bound):
    return list(chain.from_iterable(product(symbols, repeat=d) for d in range(bound + 1)))


def observe(model, word, start=None):
    state = model["initial"] if start is None else start
    observation = []
    for symbol in word:
        transition = model["states"][state][symbol]
        state = transition["next"]
        observation.append(transition["out"])
    return state, tuple(observation)


def model_from_edges(size, edges):
    names = [str(i) for i in range(size)]
    cells = iter(edges)
    rows = {}
    for state in names:
        rows[state] = {}
        for symbol in ("a", "b"):
            target, out = next(cells)
            rows[state][symbol] = {"next": str(target), "out": str(out)}
    return {"states": rows, "alphabet": ["b", "a"], "initial": "0"}


def verify_certificate(left, right, certificate):
    """Check total coverage, initial equality, and congruence without the search algorithm."""
    signatures = {}
    initial = []
    for side, table in (("left", left), ("right", right)):
        labels = certificate[side]
        initial.append(labels[table["initial"]])
        seen = {table["initial"]}
        frontier = list(seen)
        for state in frontier:
            for edge in table["states"][state].values():
                if edge["next"] not in seen:
                    seen.add(edge["next"])
                    frontier.append(edge["next"])
        assert set(labels) == seen
        for state, label in labels.items():
            signature = tuple((row["out"], labels[row["next"]])
                              for _, row in sorted(table["states"][state].items()))
            assert signatures.setdefault(label, signature) == signature
    assert initial[0] == initial[1]


def check_pair(left, right, probes, left_outputs, right_outputs):
    first = next((w for w, a, b in zip(probes, left_outputs, right_outputs) if a != b), None)
    actual = compare(left, right)
    compact = compare(left, right, compact=True)
    if first is None:
        assert compact["equivalent"]
        verify_certificate(left, right, compact["certificate"])
    else:
        assert compact == actual
    assert actual["equivalent"] == (first is None)
    if first is None:
        relation = set(map(tuple, actual["relation"]))
        assert (left["initial"], right["initial"]) in relation
        for p, q in relation:
            for symbol in left["alphabet"]:
                a = left["states"][p][symbol]
                b = right["states"][q][symbol]
                assert a["out"] == b["out"] and (a["next"], b["next"]) in relation
    else:
        assert tuple(actual["word"]) == first
        for m, key in [(left, "left_trace"), (right, "right_trace")]:
            path = actual[key]
            assert len(path) == len(first)
            assert tuple(step["out"] for step in path) == observe(m, first)[1]
            for i, step in enumerate(path):
                assert step["input"] == first[i]
                assert step["from"] == observe(m, first[:i])[0]
                assert step["to"] == observe(m, first[:i + 1])[0]


def check_quotient(model):
    probes = words(sorted(model["alphabet"]), len(model["states"]) - 1)
    reachable = {observe(model, w)[0] for w in probes}
    result = minimize(model)
    quotient = result["machine"]
    mapping = result["mapping"]
    assert set(mapped for mapped in mapping if mapping[mapped] is not None) == reachable
    assert set(result["unreachable"]) == model["states"].keys() - reachable
    assert {mapping[p] for p in reachable} == quotient["states"].keys()
    assert mapping[model["initial"]] == quotient["initial"]
    for p in reachable:
        for symbol in model["alphabet"]:
            a = model["states"][p][symbol]
            b = quotient["states"][mapping[p]][symbol]
            assert b["out"] == a["out"] and b["next"] == mapping[a["next"]]
    for p, q in combinations(reachable, 2):
        same_outputs = all(observe(model, w, p)[1] == observe(model, w, q)[1] for w in probes)
        assert (mapping[p] == mapping[q]) == same_outputs


def main():
    probes = words(["a", "b"], 3)
    choices = list(product(range(2), range(2)))
    tables = [model_from_edges(2, e) for e in product(choices, repeat=4)]
    streams = [tuple(observe(m, w)[1] for w in probes) for m in tables]
    for i, left in enumerate(tables):
        check_quotient(left)
        for j, right in enumerate(tables):
            check_pair(left, right, probes, streams[i], streams[j])
    print("256 two-state binary machines, 65,536 ordered comparisons in each mode and 256 quotients passed")

    rng = random.Random(7421)
    def random_model():
        size = rng.randint(1, 4)
        return model_from_edges(size, [(rng.randrange(size), rng.randrange(2)) for _ in range(2 * size)])

    for _ in range(150):
        left, right = random_model(), random_model()
        probes = words(["a", "b"], len(left["states"]) + len(right["states"]) - 1)
        check_pair(left, right, probes,
                   [observe(left, w)[1] for w in probes], [observe(right, w)[1] for w in probes])
        check_quotient(left)
        check_quotient(right)
    print("150 seeded larger comparisons in each mode and 300 further quotient checks passed")


if __name__ == "__main__":
    main()
