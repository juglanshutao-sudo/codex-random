"""Deterministic design grid and named negative controls; all resistance values in ohms."""


def circuit(nodes, edges):
    return {"source": "s", "sink": "t", "nodes": nodes, "edges": edges}


def bridge(unbalanced=False):
    return circuit(["s", "a", "b", "t"], [
        ["upper-in", "s", "a", 1], ["upper-out", "a", "t", 1],
        ["lower-in", "s", "b", 1], ["lower-out", "b", "t", 2 if unbalanced else 1],
        ["cross", "a", "b", 1],
    ])


def family(m, shared):
    fork = "fork" if shared else "s"
    names = ["s", "t"] + (["fork"] if shared else [])
    edges = [["trunk", "s", fork, shared]] if shared else []
    for j in range(m):
        mid = f"arm{j+1}"
        names.append(mid)
        edges.extend([[f"in{j+1}", fork, mid, 2], [f"out{j+1}", mid, "t", 2]])
    return circuit(names, edges)


def study_cases():
    for m in (1, 2, 4, 8, 12):
        for shared in (0, 1, 4, 20):
            yield f"bundle-m{m}-B{shared}", m, shared, family(m, shared)
    for name, data in (
        ("series", circuit(["s", "a", "t"], [["left", "s", "a", 2], ["right", "a", "t", 3]])),
        ("parallel", circuit(["s", "t"], [["small", "s", "t", 2], ["large", "s", "t", 3]])),
        ("balanced", bridge()), ("unbalanced", bridge(True)),
        ("pendant-loop", circuit(["s", "t", "a", "x", "y"], [
            ["left", "s", "a", 2], ["right", "a", "t", 3], ["spur", "a", "x", 1],
            ["upper", "x", "y", 1], ["lower", "x", "y", 2]])),
        ("floating", circuit(["s", "t", "x", "y"], [["live", "s", "t", 2], ["float", "x", "y", 3]])),
        ("open", circuit(["s", "t", "a"], [["isolated", "s", "a", 1]])),
    ):
        yield name, None, None, data


def mechanism_controls():
    yield "equal-current-short", circuit(["s", "t"], [
        ["test", "s", "t", 1], ["bypass", "s", "t", 1]])
    yield "equal-current-long", circuit(["s", "a", "t"], [
        ["test", "s", "a", 1], ["rest", "a", "t", 2], ["bypass", "s", "t", 3]])
    yield "current-rank-reversal", circuit(["s", "a", "t"], [
        ["low-r1", "s", "a", 1], ["low-r2", "s", "a", 1],
        ["high-r30", "a", "t", 30], ["high-r60", "a", "t", 60]])
    yield "complete-four", circuit(["s", "a", "b", "t"], [
        [u+v, u, v, "3/2"] for u, v in
        (("s","a"), ("s","b"), ("s","t"), ("a","b"), ("a","t"), ("b","t"))])
