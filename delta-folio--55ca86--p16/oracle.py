"""Independent rule interpretation by full product enumeration and synchronous rounds."""
from itertools import product


def fixed_point(program, inputs):
    tables = {name: set() for name in program.arity}
    for (name, row), count in inputs.items():
        if count > 0:
            tables[name].add(row)
    visits = 0
    rounds = 0
    while True:
        rounds += 1
        pending = set()
        for rule in program.rules:
            for rows in product(*(tables[a.relation] for a in rule.body)):
                visits += len(rows)
                binding = {}
                equal = True
                for atom, values in zip(rule.body, rows):
                    for (isvar, term), v in zip(atom.terms, values):
                        expected = binding.setdefault(term, v) if isvar else term
                        if expected != v:
                            equal = False
                if equal:
                    row = tuple(binding[v] if isvar else v for isvar, v in rule.head.terms)
                    if row not in tables[rule.head.relation]:
                        pending.add((rule.head.relation, row))
        if not pending:
            return tables, {"rounds": rounds, "tuple_visits": visits}
        for name, row in pending:
            tables[name].add(row)
