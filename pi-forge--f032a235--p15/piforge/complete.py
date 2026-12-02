"""Extend a requested independent set to complete repeating-variable bases."""
from .algebra import columns, kernel, reduce_rows
from .model import Invalid, expect, formula, parse
from .solve import derive
from .verify import verify


def complete(raw, given=None, limit=12):
    expect(isinstance(raw, dict), "expected a physical-variable table")
    model = parse(raw if given is None else dict(raw, repeating=given))
    given = model.repeating or []
    expect(type(limit) is int and limit > 0, "limit must be positive")
    n = len(model.variables)
    rank = len(reduce_rows(model.matrix, n)[1])
    selected = [model.variables.index(name) for name in given]
    _, relations = kernel(columns(model.matrix, selected), list(range(len(selected))))
    if relations:
        raise Invalid("dependent repeating variables: dimensionless product " +
                      formula(given, relations[0]) + " witnesses dependence")
    available = [i for i in range(n) if i not in selected]

    def generate(chosen, offset):
        need = rank - len(chosen)
        if not need:
            yield chosen
            return
        for pos in range(offset, len(available)-need+1):
            candidate = chosen + [available[pos]]
            if len(reduce_rows(columns(model.matrix, candidate), len(candidate))[1]) == len(candidate):
                yield from generate(candidate, pos+1)

    found = []
    for indices in generate(selected, 0):
        if len(found) == limit:
            return dict(given=given, rank=rank, truncated=True, completions=found)
        repeating = [model.variables[i] for i in indices]
        spec = dict(raw, repeating=repeating)
        cert = derive(spec)
        verify(spec, cert)
        found.append(dict(repeating=repeating, added=repeating[len(given):], certificate=cert))
    return dict(given=given, rank=rank, truncated=False, completions=found)
