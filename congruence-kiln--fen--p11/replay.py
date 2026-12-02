"""Check the witness against a trusted worksheet. Independent of the closure producer."""
def require(condition, message):
    if not condition:
        raise ValueError(message)

def index(value, length, name):
    require(type(value) is int and 0 <= value < length, f"invalid {name}: {value!r}")
    return value

def verify(problem, cert):
    require(type(cert) is dict and cert.get("format") == "kiln/1", "unknown certificate format")
    fields = ("steps", "classes", "members", "roots", "verdicts")
    require(all(type(cert.get(k)) is list for k in fields), "missing or invalid fields")
    nodes = problem.nodes
    proved = []
    for n, step in enumerate(cert["steps"]):
        require(type(step) is list and step and type(step[0]) is str, f"invalid step {n}")
        rule = step[0]
        if rule == "given" and len(step) == 2:
            result = problem.givens[index(step[1], len(problem.givens), "premise")]
        elif rule == "refl" and len(step) == 2:
            x = index(step[1], len(nodes), "term")
            result = (x, x)
        elif rule == "sym" and len(step) == 2:
            a, b = proved[index(step[1], n, "reference")]
            result = (b, a)
        elif rule == "trans" and len(step) == 3:
            a, b = proved[index(step[1], n, "reference")]
            c, d = proved[index(step[2], n, "reference")]
            require(b == c, f"transitivity mismatch at step {n}")
            result = (a, d)
        elif rule == "cong" and len(step) == 4:
            a, b = (index(x, len(nodes), "term") for x in step[1:3])
            f, xs = nodes[a]
            g, ys = nodes[b]
            refs = step[3]
            require(type(refs) is list and f == g and len(xs) == len(ys) == len(refs),
                    f"function signature mismatch at step {n}")
            for ref, x, y in zip(refs, xs, ys):
                require(proved[index(ref, n, "reference")] == (x,y), f"argument mismatch at step {n}")
            result = (a, b)
        else:
            raise ValueError(f"unknown or malformed proof rule at step {n}")
        proved.append(result)

    classes, members = cert["classes"], cert["members"]
    require(len(classes) == len(members) == len(nodes), "wrong partition size")
    model = {}
    for i, (name, args) in enumerate(nodes):
        c = index(classes[i], len(nodes), "class representative")
        require(classes[c] == c and c <= i, "inconsistent canonical representative")
        require(proved[index(members[i], len(proved), "member proof")] == (i, c),
                "invalid class membership proof")
        key = (name, tuple(classes[a] for a in args))
        require(model.setdefault(key, c) == c, "model assigns multiple values to an application")
    require(all(classes[a] == classes[b] for a, b in problem.givens), "model violates an input equality")
    require(len(cert["roots"]) == len(cert["verdicts"]) == len(problem.queries), "wrong query count")
    for (a, b), root, verdict in zip(problem.queries, cert["roots"], cert["verdicts"]):
        require(type(verdict) is bool and verdict == (classes[a] == classes[b]), "incorrect verdict")
        if verdict:
            require(proved[index(root, len(proved), "proof root")] == (a, b), "wrong query proof")
        else:
            require(root is None, "unexpected proof for separated values")
    return proved
