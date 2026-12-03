"""Replay using sparse relations. Does not call the analyzer or its matrix code."""
from collections import defaultdict
import json

from language import digest, require


def same(a, b):
    # Python equality otherwise identifies JSON true with integer 1.
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def direct(functions, version):
    edges = {}
    for source, body in functions.items():
        reachable = set()
        if version >= 3:
            # Construct one concrete representative per guard valuation and interpret first-match.
            for mask in range(1 << len(body["params"])):
                values = {p: (mask >> k) & 1 for k, p in enumerate(body["params"])}
                for number, branch in enumerate(body["rules"], 1):
                    if all(values[p] == int(sign == "pos") for p, sign in branch["when"].items()):
                        reachable.add(number)
                        break
        for i, rule in enumerate(body["rules"], 1):
            if "args" not in rule or (version >= 3 and i not in reachable):
                continue
            rel = set()
            for old, param in enumerate(body["params"]):
                for new, expr in enumerate(rule["args"]):
                    if version >= 2 and type(expr) is int and expr == 0:
                        rel.add((old, new, rule["when"].get(param) == "pos"))
                    if expr == param:
                        rel.add((old, new, False))
                    if expr == {"pred":param}:
                        rel.add((old, new, True))
            edges[f"{source}#{i}"] = (source, rule["call"], frozenset(rel))
    return edges


def product(left, right):
    require(left[1] == right[0], "provenance endpoints do not match")
    weak, strict = set(), set()
    for i,k,s in left[2]:
        for m,j,t in right[2]:
            if k == m:
                (strict if s or t else weak).add((i,j))
    return (left[0], right[1], frozenset((i,j,False) for i,j in weak - strict)
            | frozenset((i,j,True) for i,j in strict))


def display(key, functions):
    a,b,rel = key
    rows = [["."] * len(functions[b]["params"]) for _ in functions[a]["params"]]
    for i,j,strict in rel:
        rows[i][j] = "<" if strict else "="
    return {"source":a, "target":b, "rows":["".join(row) for row in rows]}


def verify(program, functions, cert):
    fields = {"format", "program_sha256", "budget", "generators", "table", "idempotents",
              "omitted", "witness", "status"}
    require(isinstance(cert, dict) and set(cert) == fields, "invalid report fields")
    require(cert["format"] in ("descent-closure/1","descent-closure/2","descent-closure/3") and cert["program_sha256"] == digest(program),
            "wrong certificate version or program digest")
    budget = cert["budget"]
    require(type(budget) is int and 1 <= budget <= 2048, "invalid budget")
    table = cert["table"]
    require(isinstance(table, list) and len(table) <= budget, "invalid table size")
    edges = direct(functions, int(cert["format"].split("/")[-1]))
    expected_edges = {key:display(g,functions) for key,g in edges.items()}
    require(same(expected_edges,cert["generators"]), "generator mismatch")
    keys = []
    members = set()

    def replay(row):
        require(isinstance(row,dict) and set(row) == {"source","target","rows","edge","prefix"},
                "invalid row fields")
        label, prefix = row["edge"], row["prefix"]
        require(isinstance(label,str) and label in edges, "unknown provenance edge")
        result = edges[label]
        if prefix is not None:
            require(type(prefix) is int and 0 <= prefix < len(keys), "invalid provenance prefix")
            result = product(keys[prefix], result)
        expected = display(result, functions)
        require(all(same(row[k], v) for k,v in expected.items()), "replayed matrix differs")
        require(result not in members, "duplicate matrix")
        return result

    for row in table:
        key = replay(row)
        keys.append(key)
        members.add(key)
    partial = cert["omitted"] is not None
    if partial:
        require(len(table) == budget, "claimed truncation before budget exhaustion")
        replay(cert["omitted"])
    else:
        require(all(g in members for g in edges.values()), "missing direct matrix")
        outgoing = defaultdict(set)
        for edge in edges.values():
            outgoing[edge[0]].add(edge)
        for g in keys:
            for edge in outgoing[g[1]]:
                require(product(g,edge) in members, "table is not closed under an input edge")
    expected = []
    witness = None
    for i, key in enumerate(keys):
        if key[0] != key[1] or product(key,key) != key:
            continue
        diag = [p for j,p in enumerate(functions[key[0]]["params"]) if (j,j,True) in key[2]]
        expected.append({"node":i,"strict_diagonal":diag})
        if not diag and witness is None:
            prefix, labels = i, []
            while prefix is not None:
                row = table[prefix]
                labels.append(row["edge"])
                prefix = row["prefix"]
            witness = {"node":i,"path":labels[::-1]}
    require(same(cert["idempotents"],expected), "idempotent set or strict diagonal differs")
    require(same(cert["witness"],witness), "witness differs")
    status = "resource-limit" if partial else "criterion-unproved" if witness else "proved"
    require(cert["status"] == status, "status disagrees with certificate")
    return {"verified":True,"status":status,"complete":not partial,"nodes":len(table),
            "idempotents":len(expected)}
