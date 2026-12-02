"""Check proof instructions under an input-derived context. Does not import counter."""
from math import prod
from collections import defaultdict


def require(condition, message):
    if not condition:
        raise ValueError(message)


def residual(rows, literal):
    allowed = frozenset({-literal})
    return frozenset(c - allowed for c in rows if literal not in c)


def replay_units(formula, scope, units):
    require(isinstance(units, list), "invalid unit list")
    unused = set(scope)
    if not units:
        return formula, unused
    # Independently track live literal sets. A known singleton stays a
    # justification until its variable is consumed. No solver heap or xor.
    literals = [set(row) for row in formula]
    incidence = defaultdict(list)
    justified = set()
    for i, row in enumerate(literals):
        for x in row:
            incidence[x].append(i)
        if len(row) == 1:
            justified.update(row)
    satisfied = set()
    for lit in units:
        require(type(lit) is int and abs(lit) in unused and lit in justified,
                "unjustified unit")
        unused.remove(abs(lit))
        satisfied.update(incidence[lit])
        for i in incidence[-lit]:
            if i in satisfied:
                continue
            row = literals[i]
            row.remove(-lit)
            if len(row) == 1:
                justified.update(row)
    return frozenset(frozenset(row) for i, row in enumerate(literals)
                     if i not in satisfied), unused


def check(instance, report):
    require(isinstance(report, dict) and report.get("format") == "component-count/1",
            "unknown report format")
    require(report["input_sha256"] == instance.sha256, "input SHA-256 mismatch")
    nodes = report["nodes"]
    require(isinstance(nodes, list) and len(nodes) > 0, "proof must contain nodes")
    # This implementation represents clauses as sets and verifies each proposed
    # partition explicitly; it does not run propagation or graph search heuristics.
    original = map(frozenset, instance.rows)
    rows = frozenset(c for c in original if c.isdisjoint(-x for x in c))
    domain = frozenset(range(1, instance.variables + 1))
    seen = {}

    def visit(index, parent_index, formula, scope):
        require(type(index) is int and 0 <= index < parent_index, "invalid proof reference")
        if index in seen:
            old_formula, old_scope, old_count = seen[index]
            require((old_formula, old_scope) == (formula, scope), "reused node context mismatch")
            return old_count
        step = nodes[index]
        op = step["op"]
        if op == "conflict":
            require(frozenset() in formula, "missing empty clause")
            value = 0
        elif op == "true":
            require(not formula and not scope, "true leaf has residual constraints or variables")
            value = 1
        elif op == "reduce":
            narrowed, unused = replay_units(formula, scope, step["units"])
            used = frozenset(abs(lit) for c in narrowed for lit in c)
            free = len(unused - used)
            require(type(step["free"]) is int and step["free"] == free, "invalid free factor")
            value = visit(step["child"], index, narrowed, used) << free
        elif op == "decision":
            v = step["variable"]
            require(type(v) is int and v in scope, "invalid decision")
            other = scope - {v}
            value = visit(step["false"], index, residual(formula, -v), other)
            value += visit(step["true"], index, residual(formula, v), other)
        elif op == "product":
            factors = step["factors"]
            require(isinstance(factors, list) and len(factors) >= 2, "expected at least two factors")
            scopes = []
            membership = {}
            for i, part in enumerate(factors):
                variables = part["variables"]
                require(isinstance(variables, list) and variables
                        and all(type(v) is int and v in scope for v in variables),
                        "invalid factor variables")
                for v in variables:
                    require(v not in membership, "factor domains overlap")
                    membership[v] = i
                scopes.append(frozenset(variables))
            require(membership.keys() == scope, "factor domains do not cover the parent")
            subsets = [set() for _ in factors]
            for clause in formula:
                owners = {membership[abs(x)] for x in clause}
                require(len(owners) == 1, "factor partition crosses a clause or hides a conflict")
                subsets[owners.pop()].add(clause)
            value = prod(visit(part["child"], index, frozenset(subset), part_scope)
                         for part, subset, part_scope in zip(factors, subsets, scopes))
        else:
            raise ValueError(f"unknown proof step {op!r}")
        seen[index] = (formula, scope, value)
        return value

    result = visit(report["root"], len(nodes), rows, domain)
    require(len(seen) == len(nodes), "unreachable proof nodes")
    require(report["models"] == str(result), "count differs from proof")
    witness = report["witness"]
    if result:
        require(isinstance(witness, list) and len(witness) == instance.variables
                and all(type(x) is int and abs(x) == v for v, x in enumerate(witness, 1)),
                "invalid complete witness")
        true_literals = set(witness)
        require(all(any(x in true_literals for x in c) for c in instance.rows),
                "witness violates input")
    else:
        require(witness is None, "unsatisfiable input cannot have a witness")
    return {"models": str(result), "verified_nodes": len(seen),
            "witness": "checked" if result else "unsatisfiable"}
