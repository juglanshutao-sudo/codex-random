"""Prototype: enumerate first-repeat traces versus actual exit traces on two tiny CFGs."""

def first_repeat(graph, path):
    last = path[-1]
    if last in path[:-1] or not graph[last]:
        yield path
    else:
        for child in graph[last]:
            yield from first_repeat(graph, path + [child])


graphs = [
    ("optional loop", {"choose": ["poll", "done"], "poll": ["poll", "done"], "done": []}),
    ("closed ring", {"a": ["b"], "b": ["a"]}),
]
for name, graph in graphs:
    print(name)
    for start in graph:
        traces = list(first_repeat(graph, [start]))
        finite = [p for p in traces if not graph[p[-1]]]
        for label, paths in [("first-repeat", traces), ("simple exit paths", finite)]:
            intersection = sorted(set.intersection(*(set(p) for p in paths))) if paths else None
            print(start, label, intersection)
