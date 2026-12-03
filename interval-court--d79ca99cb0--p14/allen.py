"""Allen interval networks over a linearly ordered, unbounded time domain."""
from collections import deque
from functools import lru_cache
from itertools import combinations, product

LABELS = ("p", "m", "o", "s", "d", "f", "eq", "fi", "di", "si", "oi", "mi", "pi")
BIT = {name: 1 << i for i, name in enumerate(LABELS)}
ALL = (1 << len(LABELS)) - 1
# Ranks of left.start, left.end, right.start, right.end in each order type.
FORWARD = [(0, 1, 2, 3), (0, 1, 1, 2), (0, 2, 1, 3), (0, 1, 0, 2),
           (1, 2, 0, 3), (1, 2, 0, 2)]
ORDERS = FORWARD + [(0, 1, 0, 1)] + [r[2:] + r[:2] for r in reversed(FORWARD)]
RANK_BIT = {ranks: 1 << i for i, ranks in enumerate(ORDERS)}
MAX_INTERVALS = 32
MAX_CLAIMS = 4096


def relation(left, right):
    points = (*left, *right)
    rank = {value: i for i, value in enumerate(sorted(set(points)))}
    return RANK_BIT[tuple(rank[value] for value in points)]


def atoms(mask):
    while mask:
        atom = mask & -mask
        yield atom
        mask ^= atom


def names(mask):
    return [LABELS[atom.bit_length() - 1] for atom in atoms(mask)]


@lru_cache(maxsize=8192)
def inverse(mask):
    return sum(1 << (13 - atom.bit_length()) for atom in atoms(mask))


@lru_cache(maxsize=1)
def composition_table():
    spans = tuple(combinations(range(6), 2))
    pair = {(a, b): relation(a, b) for a, b in product(spans, repeat=2)}
    table = {}
    for a, b, c in product(spans, repeat=3):
        key = pair[a, b], pair[b, c]
        table[key] = table.get(key, 0) | pair[a, c]
    return table


@lru_cache(maxsize=16384)
def compose(left, right):
    if left and right and (left == ALL or right == ALL):
        # Given the fixed outer pair, choose the unconstrained intermediate
        # interval to realize the specified relation to its other neighbor.
        return ALL
    result = 0
    table = composition_table()
    for a in atoms(left):
        for b in atoms(right):
            result |= table[a, b]
    return result


def label_mask(values):
    if not isinstance(values, list) or any(not isinstance(v, str) or v not in BIT for v in values):
        raise ValueError("allow must be an array of Allen labels: " + ", ".join(LABELS))
    return sum(BIT[v] for v in set(values))


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 128 and bool(value.strip())


def validate(doc):
    if not isinstance(doc, dict) or set(doc) != {"intervals", "constraints"}:
        raise ValueError("network requires exactly intervals and constraints")
    labels = doc["intervals"]
    if (not isinstance(labels, list) or not 1 <= len(labels) <= MAX_INTERVALS
            or not all(map(identifier, labels)) or len(set(labels)) != len(labels)):
        raise ValueError(f"intervals must contain 1..{MAX_INTERVALS} unique nonblank names up to 128 characters")
    claims = doc["constraints"]
    if not isinstance(claims, list) or len(claims) > MAX_CLAIMS:
        raise ValueError(f"constraints must be an array of up to {MAX_CLAIMS} claims")
    seen = set()
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict) or set(claim) != {"id", "left", "right", "allow"}:
            raise ValueError(f"constraints[{i}] requires exactly id, left, right, allow")
        cid = claim["id"]
        if not identifier(cid) or cid in seen:
            raise ValueError(f"constraints[{i}] requires a unique nonblank id up to 128 characters")
        seen.add(cid)
        if claim["left"] not in labels or claim["right"] not in labels:
            raise ValueError(f"{cid}: unknown interval")
        label_mask(claim["allow"])


def closure(doc):
    labels = doc["intervals"]
    n = len(labels)
    index = {v: i for i, v in enumerate(labels)}
    matrix = [[BIT["eq"] if i == j else ALL for j in range(n)] for i in range(n)]
    used = {}
    for claim in doc["constraints"]:
        i, j = index[claim["left"]], index[claim["right"]]
        previous = matrix[i][j]
        allowed = previous & label_mask(claim["allow"])
        matrix[i][j], matrix[j][i] = allowed, inverse(allowed)
        sources = used.setdefault(tuple(sorted((i, j))), [])
        sources.append(claim["id"])
        if not allowed:
            return matrix, {"kind": "input_intersection", "left": labels[i], "right": labels[j],
                            "prior": names(previous), "claim_ids": sources}, 0
    updates = 0
    changed = True
    while changed:
        changed = False
        for k in range(n):
            for i, j in combinations(range(n), 2):
                if k in (i, j):
                    continue
                previous = matrix[i][j]
                implied = compose(matrix[i][k], matrix[k][j])
                allowed = previous & implied
                if allowed == previous:
                    continue
                changed = True
                updates += 1
                matrix[i][j], matrix[j][i] = allowed, inverse(allowed)
                if not allowed:
                    conflict = {"kind": "empty_path", "left": labels[i], "via": labels[k],
                                "right": labels[j], "prior": names(previous),
                                "left_via": names(matrix[i][k]), "via_right": names(matrix[k][j]),
                                "implied": names(implied)}
                    return matrix, conflict, updates
    return matrix, None, updates


def endpoint_model(size, restrictions):
    """Quotient by required ties, then rank the strict-order DAG by longest path."""
    parent = list(range(2 * size))

    def root(point):
        while parent[point] != point:
            parent[point] = parent[parent[point]]
            point = parent[point]
        return point

    strict = [(2 * i, 2 * i + 1) for i in range(size)]
    for i, j, atom in restrictions:
        ranks = ORDERS[atom.bit_length() - 1]
        points = (2*i, 2*i+1, 2*j, 2*j+1)
        by_rank = {}
        for point, rank in zip(points, ranks):
            if rank in by_rank:
                parent[root(point)] = root(by_rank[rank])
            else:
                by_rank[rank] = point
        strict.extend((by_rank[r], by_rank[r+1]) for r in range(len(by_rank)-1))
    successors = {root(p): set() for p in range(len(parent))}
    indegree = dict.fromkeys(successors, 0)
    for low, high in strict:
        a, b = root(low), root(high)
        if a == b:
            return None
        if b not in successors[a]:
            successors[a].add(b)
            indegree[b] += 1
    queue = deque(p for p, degree in indegree.items() if degree == 0)
    ranks = dict.fromkeys(successors, 0)
    visited = 0
    while queue:
        a = queue.popleft()
        visited += 1
        for b in successors[a]:
            ranks[b] = max(ranks[b], ranks[a] + 1)
            indegree[b] -= 1
            if indegree[b] == 0:
                queue.append(b)
    if visited != len(successors):
        return None
    return [(ranks[root(2*i)], ranks[root(2*i+1)]) for i in range(size)]


def exact(matrix, budget):
    size = len(matrix)
    pairs = sorted(((i, j, matrix[i][j]) for i, j in combinations(range(size), 2)
                    if matrix[i][j] != ALL), key=lambda edge: edge[2].bit_count())
    base = [(i, j, mask) for i, j, mask in pairs if mask.bit_count() == 1]
    choices = [(i, j, mask) for i, j, mask in pairs if mask.bit_count() > 1]
    stack = [()]
    nodes = 0
    while stack:
        if nodes == budget:
            return "unknown", None, nodes
        decisions = stack.pop()
        nodes += 1
        model = endpoint_model(size, (*base, *decisions))
        if model is None:
            continue
        for i, j, mask in choices:
            if not relation(model[i], model[j]) & mask:
                # Each child requires one distinct allowed relation. This edge
                # must be satisfied in any feasible child, so depth is finite.
                stack.extend(decisions + ((i, j, atom),) for atom in reversed(tuple(atoms(mask))))
                break
        else:
            return "sat", model, nodes
    return "unsat", None, nodes


def replay(doc, model):
    validate(doc)
    if not isinstance(model, dict) or set(model) != set(doc["intervals"]):
        raise ValueError("model must contain exactly the network's interval names")
    for key, span in model.items():
        if (not isinstance(span, (tuple, list)) or len(span) != 2
                or any(type(x) is not int for x in span) or span[0] >= span[1]):
            raise ValueError(f"{key}: expected two integer ranks, start < end")
    checks = []
    for claim in doc["constraints"]:
        atom = names(relation(model[claim["left"]], model[claim["right"]]))[0]
        checks.append({"id": claim["id"], "observed": atom, "valid": atom in claim["allow"]})
    return {"valid": all(c["valid"] for c in checks), "claims": checks}


def evaluate(doc, budget=10000, propagate_only=False):
    validate(doc)
    if type(budget) != int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    labels = doc["intervals"]
    matrix, conflict, updates = closure(doc)
    out = {"closure": "conflict" if conflict else "path_consistent",
           "propagation_updates": updates,
           "pairs": [{"left": labels[i], "right": labels[j], "allow": names(matrix[i][j])}
                     for i, j in combinations(range(len(labels)), 2)]}
    if conflict:
        return dict(out, status="unsat", conflict=conflict)
    if propagate_only:
        return dict(out, status="path_consistent")
    status, model, nodes = exact(matrix, budget)
    out.update(status=status, search={"nodes": nodes, "budget": budget})
    if status == "sat":
        out["model"] = dict(zip(labels, model))
        if not replay(doc, out["model"])["valid"]:
            raise AssertionError("internal model replay failed")
    elif status == "unsat":
        out["conflict"] = {"kind": "endpoint_search_exhausted"}
    else:
        out["reason"] = "node_budget"
    return out
