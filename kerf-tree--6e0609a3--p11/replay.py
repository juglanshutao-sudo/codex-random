"""Witness reader. This module does not import the search or its tree builders."""
from collections import Counter
from job import digest, fields, require


def inspect(job, trees):
    require(type(trees) is list and len(trees) == len(job.sheets), "wrong number of stock roots")
    requested = {p.id: p for p in job.parts}
    counted = Counter()
    cuts, leaves, sheets = [], [], []
    totals = dict(stock=0, parts=0, kerf=0, offcuts=0, unopened=0)
    nodes = 0

    def visit(sheet, node, path, x, y, w, h):
        nonlocal nodes
        nodes += 1
        require(nodes <= 10000 and len(path) <= 260, "tree exceeds replay size limit")
        require(type(node) is dict and "kind" in node, f"{path}: missing node kind")
        size = node.get("size")
        require(type(size) is list and len(size) == 2 and all(type(d) is int for d in size)
                and size == [w, h], f"{path}: dimensions disagree with parent")
        place = dict(sheet=sheet, path=path, rect=[x, y, w, h])
        kind = node["kind"]
        if kind == "part":
            fields(node, ("kind", "size", "id", "rotated"), path)
            name, rotated = node["id"], node["rotated"]
            require(type(name) is str and name in requested, f"{path}: unknown part id")
            p = requested[name]
            require(type(rotated) is bool and (not rotated or p.rotate), f"{path}: rotation forbidden")
            expected = (p.h, p.w) if rotated else (p.w, p.h)
            require((w, h) == expected, f"{path}: part does not fit its finished dimensions")
            counted[name] += 1
            totals["parts"] += w*h
            leaves.append(dict(place, kind=kind, id=name, rotated=rotated))
        elif kind == "offcut":
            fields(node, ("kind", "size"), path)
            account = "unopened" if path == "R" else "offcuts"
            totals[account] += w*h
            leaves.append(dict(place, kind=account))
        elif kind == "cut":
            fields(node, ("kind", "size", "axis", "at", "a", "b"), path)
            axis, at, k = node["axis"], node["at"], job.kerf
            require(axis in ("V", "H") and type(at) is int and w > 0 and h > 0, f"{path}: bad cut")
            length, span = (w, h) if axis == "V" else (h, w)
            far = length - at - k
            require(min(at, far) >= 0 and max(at, far) > 0 and (k > 0 or min(at, far) > 0),
                    f"{path}: cut outside plate or empty zero-kerf cut")
            if axis == "V":
                a, b, band = [x, y, at, h], [x + at + k, y, far, h], [x + at, y, k, h]
            else:
                a, b, band = [x, y, w, at], [x, y + at + k, w, far], [x, y + at, w, k]
            require(w*h == a[2]*a[3] + b[2]*b[3] + band[2]*band[3], f"{path}: cut area mismatch")
            totals["kerf"] += k*span
            cuts.append(dict(place, no=len(cuts)+1, axis=axis, offset=at, band=band,
                             a_size=a[2:], b_size=b[2:]))
            visit(sheet, node["a"], path+"A", *a)
            visit(sheet, node["b"], path+"B", *b)
        else:
            raise ValueError(f"{path}: unknown node kind")

    for index, (s, tree) in enumerate(zip(job.sheets, trees), 1):
        sheets.append(dict(no=index, id=s.id, copy=s.copy, size=[s.w, s.h]))
        totals["stock"] += s.w*s.h
        visit(index, tree, "R", 0, 0, s.w, s.h)
    require(counted == Counter({p.id: p.qty for p in job.parts}), "part quantities disagree with order")
    require(totals["stock"] == sum(totals[k] for k in ("parts", "kerf", "offcuts", "unopened")),
            "job material balance mismatch")
    return dict(sheets=sheets, cuts=cuts, leaves=leaves, counts=dict(counted), area_mm2=totals)


def verify(job, cert):
    require(type(cert) is dict and cert.get("schema") == "kerf-tree/1", "unknown certificate format")
    require(cert.get("status") == "feasible", "replay requires a feasible witness")
    fields(cert, ("schema", "order_sha256", "status", "reason", "exact_work", "trees", "inspection"),
           "certificate")
    require(cert["order_sha256"] == job.digest, "order fingerprint mismatch")
    require(cert["reason"] in ("greedy_witness", "exact_witness") and
            type(cert["exact_work"]) is int and cert["exact_work"] >= 0, "invalid search metadata")
    report = inspect(job, cert["trees"])
    require(digest(report) == digest(cert["inspection"]), "saved inspection disagrees with replay")
    return report
