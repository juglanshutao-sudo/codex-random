"""Shared JSON grammar and signed cellular incidence, without homology algorithms."""
import json
import re
from pathlib import Path

ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,47}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, maximum):
    def distinct(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs), "duplicate JSON object key")
        return data
    with Path(path).open("rb") as stream:
        raw = stream.read(maximum+1)
    require(len(raw) <= maximum, f"file exceeds {maximum} bytes")
    return json.loads(raw, object_pairs_hook=distinct)


def keys(obj, expected, label):
    require(type(obj) is dict and set(obj) == set(expected), f"invalid {label} keys")


def ids(items, label):
    require(all(isinstance(x, str) and ID.fullmatch(x) for x in items), f"invalid {label} id")
    require(len(set(items)) == len(items), f"duplicate {label} id")


def balances(vertices, edges, coeffs):
    total = dict.fromkeys(vertices, 0)
    for (_, start, end), x in zip(edges, coeffs):
        total[start] -= x
        total[end] += x
    return total


def parse(data):
    keys(data, ["vertices", "edges", "faces", "query"], "complex")
    vertices, edges, faces, query = (data[k] for k in ["vertices", "edges", "faces", "query"])
    for values, cap, label in [(vertices, 40, "vertices"), (edges, 48, "edges"), (faces, 32, "faces")]:
        require(isinstance(values, list) and len(values) <= cap, f"{label} must be a list of at most {cap}")
    ids(vertices, "vertex")
    for e in edges:
        require(type(e) is list and len(e) == 3, "edge must be [id, tail, head]")
        require(e[1] in vertices and e[2] in vertices, f"unknown vertex on edge {e[0]}")
    names = [e[0] for e in edges]
    ids(names, "edge")
    index = {name: i for i, name in enumerate(names)}
    for f in faces:
        keys(f, ["id", "at", "walk"], "face")
    ids([f["id"] for f in faces], "face")
    require(all(type(f["walk"]) is list for f in faces), "face walk must be a list")
    require(sum(len(f["walk"]) for f in faces) <= 8192, "more than 8192 walk steps")
    columns = []
    for f in faces:
        here = f["at"]
        require(here in vertices, f"unknown base vertex of {f['id']}")
        counts = [0]*len(edges)
        for s, token in enumerate(f["walk"]):
            require(type(token) is str and len(token) > 1 and token[0] in "+-" and token[1:] in index,
                    f"invalid walk step {s} in {f['id']}")
            i = index[token[1:]]
            _, start, end = edges[i]
            sign = 1 if token[0] == "+" else -1
            if sign < 0:
                start, end = end, start
            require(here == start, f"discontinuous walk {f['id']} at step {s}")
            counts[i] += sign
            here = end
        require(here == f["at"], f"open attaching walk {f['id']}")
        columns.append(counts)
    require(type(query) is dict and set(query) <= set(names), "query must map known edge ids to coefficients")
    require(all(type(x) is int and x.bit_length() <= 64 for x in query.values()),
            "query coefficients must be integers of at most 64 magnitude bits")
    z = [query.get(e, 0) for e in names]
    require(not any(balances(vertices, edges, z).values()), "query is not a closed edge chain")
    return vertices, edges, [f["id"] for f in faces], columns, z
