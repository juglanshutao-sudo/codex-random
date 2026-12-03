"""Verify a claimed H1 certificate against its input, without running Smith reduction."""
import argparse
import json
import math
import sys

from complex_io import balances, keys, parse, read, require


def equal(value, expected, what):
    # Strict types: Python normally considers True equal to 1.
    require(json.dumps(value, sort_keys=True) == json.dumps(expected, sort_keys=True), f"incorrect {what}")


def vector(v, size, name):
    require(type(v) is list and len(v) == size and
            all(type(x) is int and x.bit_length() <= 3072 for x in v), f"invalid {name}")


def components(vertices, pairs):
    groups = [{v} for v in vertices]
    for u, v in pairs:
        x = next(g for g in groups if u in g)
        y = next(g for g in groups if v in g)
        if x != y:
            groups.remove(y)
            x.update(y)
    return {frozenset(g) for g in groups}


def replay(a, n, extras, operations):
    """Apply row operations to [A|extra cycles], column operations only to A."""
    m = len(a)
    work = [row[:] + [v[i] for v in extras] for i, row in enumerate(a)]
    width = n + len(extras)
    require(type(operations) is list and len(operations) <= 8192, "invalid operation count")
    for t, op in enumerate(operations):
        label = f"operation {t}"
        require(type(op) is list and len(op) >= 2 and type(op[0]) is str, f"invalid {label}")
        name = op[0].split("_")
        require(len(name) == 2 and name[0] in ("row", "col") and name[1] in ("add", "swap", "neg"),
                f"unknown {label}")
        axis, kind = name
        arity = {"add": 4, "swap": 3, "neg": 2}[kind]
        require(len(op) == arity and all(type(x) is int for x in op[1:]), f"invalid {label} arguments")
        limit = m if axis == "row" else n
        i = op[1]
        j = op[2] if kind != "neg" else i
        require(0 <= i < limit and 0 <= j < limit and (kind == "neg" or i != j), f"invalid {label} indices")
        factor = op[3] if kind == "add" else 0
        require(factor.bit_length() <= 768, f"oversize {label} factor")
        for pos in range(width if axis == "row" else m):
            r, c = (i, pos) if axis == "row" else (pos, i)
            s, d = (j, pos) if axis == "row" else (pos, j)
            if kind == "neg":
                work[r][c] *= -1
            elif kind == "swap":
                work[r][c], work[s][d] = work[s][d], work[r][c]
            else:
                work[r][c] += factor*work[s][d]
                require(work[r][c].bit_length() <= 4096, f"oversize value at {label}")
    return work


def verify(data, cert):
    keys(cert, ("format edge_order face_order forest chords cycle_basis relation_matrix operations "
                "diagonal group cycle_coordinates smith_coordinates summands order filling").split(), "certificate")
    vertices, edges, faces, boundaries, z = parse(data)
    labels = [e[0] for e in edges]
    equal(cert["format"], "cellular-h1/v1", "format")
    equal(cert["edge_order"], labels, "edge order")
    equal(cert["face_order"], faces, "face order")
    forest, chords = cert["forest"], cert["chords"]
    require(all(type(v) is list and all(type(x) is str for x in v) for v in [forest, chords]), "invalid partition")
    equal(sorted(forest+chords), sorted(labels), "forest/chord partition")
    graph = components(vertices, [(u, v) for _, u, v in edges])
    tree = components(vertices, [(u, v) for e, u, v in edges if e in forest])
    require(tree == graph and len(forest) == len(vertices)-len(graph), "forest is not spanning and acyclic")
    m, n = len(chords), len(faces)
    idx = [labels.index(c) for c in chords]

    def projected(cycle):
        vector(cycle, len(edges), "edge vector")
        require(not any(balances(vertices, edges, cycle).values()), "claimed cycle has nonzero boundary")
        return [cycle[j] for j in idx]

    basis = cert["cycle_basis"]
    require(type(basis) is list and len(basis) == m, "invalid cycle basis shape")
    for i, b in enumerate(basis):
        equal(projected(b), [int(i == j) for j in range(m)], "cycle basis chord coordinates")
    # A closed cycle with all chord coordinates zero lives on a forest, hence is zero.
    a = [[b[k] for b in boundaries] for k in idx]
    equal(cert["relation_matrix"], a, "face presentation")
    q = projected(z)
    equal(cert["cycle_coordinates"], q, "query chord coordinates")
    diag = cert["diagonal"]
    require(type(diag) is list and len(diag) <= min(m, n), "invalid diagonal length")
    vector(diag, len(diag), "diagonal")
    require(all(d > 0 for d in diag) and all(b % a == 0 for a, b in zip(diag, diag[1:])),
            "diagonal fails Smith positivity or divisibility")
    r = len(diag)
    equal(cert["group"], dict(free_rank=m-r, torsion=[d for d in diag if d > 1]), "group")
    slots = [i for i in range(m) if i >= r or diag[i] > 1]
    summands = cert["summands"]
    require(type(summands) is list and len(summands) == len(slots), "incorrect summand count")
    extras = [q]
    for s in summands:
        keys(s, ["modulus", "cycle", "coordinate"], "summand")
        extras.append(projected(s["cycle"]))
    w = replay(a, n, extras, cert["operations"])
    y = [row[n] for row in w]
    equal(cert["smith_coordinates"], y, "transformed query")
    for i in range(m):
        equal(w[i][:n], [diag[i] if i == j and i < r else 0 for j in range(n)], "replayed Smith matrix")
    for col, (i, s) in enumerate(zip(slots, summands), n+1):
        d = diag[i] if i < r else 0
        equal(s["modulus"], d, "summand modulus")
        equal(s["coordinate"], y[i] % d if d else y[i], "summand coordinate")
        equal([row[col] for row in w], [int(j == i) for j in range(m)], "original-cell generator")

    k = None
    if not any(y[r:]):
        k = 1
        for i, d in enumerate(diag):
            k = math.lcm(k, d // math.gcd(d, y[i]))
    equal(cert["order"], k, "least positive order")
    b = cert["filling"]
    if k is None:
        equal(b, None, "infinite-order filling")
    else:
        require(type(b) is dict and set(b) <= set(faces), "unknown or missing filling cells")
        coeff = [b.get(f, 0) for f in faces]
        vector(coeff, n, "face filling")
        for i in range(len(edges)):
            require(sum(x*column[i] for x, column in zip(coeff, boundaries)) == k*z[i],
                    f"filling boundary mismatch at edge {labels[i]}")
    return dict(valid=True, components=len(graph), cycle_rank=m, checked_operations=len(cert["operations"]),
                free_rank=m-r, invariants=diag, minimal_positive_order=k, filling_checked=k is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("complex")
    parser.add_argument("certificate")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(read(args.complex, 1048576), read(args.certificate, 8388608))))
    except (ValueError, OSError, RecursionError) as error:
        print(f"rejected: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
