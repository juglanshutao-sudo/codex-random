"""Slow independent reference: explicit vertex sets and ordinary edge pairs."""
import itertools
import json


def family(graph):
    labels = set(graph["vertices"])
    edges = {frozenset(pair) for pair in graph["edges"]}
    modules = []
    for count in range(1, len(labels) + 1):
        for candidate in itertools.combinations(sorted(labels), count):
            group = frozenset(candidate)
            if all(len({frozenset((v, x)) in edges for v in group}) == 1
                   for x in labels - group):
                modules.append(group)
    strong = {m for m in modules
              if not any(m & n and m - n and n - m for n in modules)}
    return set(modules), strong


if __name__ == "__main__":
    cases = [
        ("triangle-pendant", ["ab", "ac", "bc", "cd"], {"a", "b", "c", "d", "ab", "abd", "abcd"}, {"a", "b", "c", "d", "ab", "abd", "abcd"}),
        ("clique", ["ab", "ac", "ad", "bc", "bd", "cd"], None, {"a", "b", "c", "d", "abcd"}),
        ("path", ["ab", "bc", "cd"], {"a", "b", "c", "d", "abcd"}, {"a", "b", "c", "d", "abcd"}),
    ]
    for name, pairs, expected_modules, expected_strong in cases:
        graph = {"vertices": list("abcd"), "edges": [list(pair) for pair in pairs]}
        modules, strong = family(graph)
        render = lambda items: sorted("".join(sorted(m)) for m in items)
        assert set(render(strong)) == expected_strong
        if expected_modules is None:
            assert len(modules) == 15
        else:
            assert set(render(modules)) == expected_modules
        print(json.dumps(dict(case=name, graph=graph, modules=render(modules), strong=render(strong))))
