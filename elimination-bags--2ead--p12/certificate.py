"""A verifier that operates only on input graph records and the serialized TD."""
from formats import lines, numbers


def connected(nodes, adjacency):
    if not nodes:
        return True
    reached = {next(iter(nodes))}
    pending = list(reached)
    while pending:
        v = pending.pop()
        others = (adjacency[v] & nodes) - reached
        reached.update(others)
        pending.extend(others)
    return reached == nodes


def verify(graph, text):
    rows = iter(lines(text))
    num, header = next(rows, (0, []))
    if len(header) != 5 or header[:2] != ["s", "td"]:
        raise ValueError("expected s td BAGS MAX_BAG_SIZE VERTICES")
    count, size, n = numbers(header[2:], num)
    if n != graph.n:
        raise ValueError(f"graph has {graph.n} vertices, certificate claims {n}")
    if count < 1:
        raise ValueError("a decomposition requires at least one bag")
    bags = {}
    links = set()
    for num, fields in rows:
        if fields[0] == "b":
            if len(fields) < 2 or links:
                raise ValueError(f"line {num}: expected bag records before tree edges")
            i, *vertices = numbers(fields[1:], num)
            if not 1 <= i <= count or i in bags:
                raise ValueError(f"line {num}: invalid or duplicate bag {i}")
            if any(v < 1 or v > n for v in vertices) or len(set(vertices)) != len(vertices):
                raise ValueError(f"line {num}: invalid or duplicate vertex in bag {i}")
            bags[i] = set(vertices)
        else:
            if len(fields) != 2:
                raise ValueError(f"line {num}: expected a pair of bag IDs")
            i, j = numbers(fields, num)
            if not 1 <= i < j <= count or (i, j) in links:
                raise ValueError(f"line {num}: invalid or duplicate tree edge {i} {j}")
            links.add((i, j))
    if len(bags) != count:
        raise ValueError(f"declared {count} bags, received {len(bags)}")
    actual = max(map(len, bags.values()))
    if actual != size:
        raise ValueError(f"declared max bag size {size}, measured {actual}")
    adjacency = {i: set() for i in bags}
    for i, j in links:
        adjacency[i].add(j)
        adjacency[j].add(i)
    if len(links) != count - 1 or not connected(set(bags), adjacency):
        raise ValueError("bag links must form one tree")
    contains = {}
    for i, vertices in bags.items():
        for v in vertices:
            contains.setdefault(v, set()).add(i)
    for v in range(1, n + 1):
        if v not in contains:
            raise ValueError(f"vertex {v} is missing from all bags")
        if not connected(contains[v], adjacency):
            raise ValueError(f"running intersection fails for vertex {v}")
    for u, v in graph.records:
        if contains[u].isdisjoint(contains[v]):
            raise ValueError(f"edge {u} {v} is missing from all bags")
    return {"valid": True, "width": actual - 1, "bags": count,
            "max_bag_size": actual, "vertices": n}
