"""Complete small-formula DPLL and deletion-based clause minimization."""


def search(clauses, assigned):
    """Return a partial satisfying assignment, or None after exhausting branches."""
    while True:
        pending = []
        for clause in clauses:
            undecided = []
            for literal in clause:
                value = assigned.get(abs(literal))
                if value is None:
                    undecided.append(literal)
                elif value == (literal > 0):
                    break
            else:
                if not undecided:
                    return None
                pending.append(undecided)
        if not pending:
            return assigned
        shortest = min(pending, key=len)
        literal = shortest[0]
        if len(shortest) > 1:
            break
        assigned[abs(literal)] = literal > 0
        clauses = pending

    for value in (literal > 0, literal < 0):
        result = search(pending, {**assigned, abs(literal): value})
        if result is not None:
            return result
    return None


def solve(nvars, clauses):
    """Original IDs count every occurrence, even duplicates and tautologies."""
    simplified = {}
    for index, clause in enumerate(clauses, start=1):
        literals = tuple(dict.fromkeys(clause))
        unique = set(literals)
        if not any(-literal in unique for literal in literals):
            simplified[index] = literals

    def model(ids):
        partial = search([simplified[i] for i in ids], {})
        if partial is not None:
            return [partial.get(i, False) for i in range(1, nvars + 1)]
        return None

    core = list(simplified)
    full = model(core)
    if full is not None:
        return {"status": "SAT", "model": full}
    witnesses = []
    for candidate in core.copy():
        reduced = [i for i in core if i != candidate]
        witness = model(reduced)
        if witness is None:
            core = reduced
        else:
            witnesses.append({"removed": candidate, "model": witness})
    return {"status": "UNSAT", "core": core, "witnesses": witnesses}
