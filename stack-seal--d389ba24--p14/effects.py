"""Unification over value variables and right-growing stack rows."""
from dataclasses import dataclass
from itertools import count

_ids = count()


@dataclass(frozen=True)
class Var:
    sort: str
    ident: int


def var(sort='value'):
    return Var(sort, next(_ids))


@dataclass(frozen=True)
class Cell:
    rest: object
    value: object


class Mismatch(ValueError):
    pass


def resolve(term, subst):
    while isinstance(term, Var) and term in subst:
        term = subst[term]
    return term


def parts(term, subst):
    """Separate the bottom/tail from its flat sequence of value types."""
    values = []
    term = resolve(term, subst)
    while isinstance(term, Cell):
        values.append(resolve(term.value, subst))
        term = resolve(term.rest, subst)
    values.reverse()
    return term, values


def map_atoms(term, subst, transform):
    base, values = parts(term, subst)
    result = transform(base)
    for value in values:
        result = Cell(result, transform(value))
    return result


def walk(term, subst):
    return map_atoms(term, subst, lambda atom: atom)


def bind(variable, term, subst):
    # Cell values are scalar types. Only the row's tail can contain a row variable.
    if isinstance(term, Cell):
        tail = term
        while isinstance(tail, Cell):
            tail = resolve(tail.rest, subst)
        if tail == variable:
            raise Mismatch('incompatible stack heights (cyclic stack row)')
    subst[variable] = term


def unify(left, right, subst):
    pending = [(left, right)]
    while pending:
        left, right = (resolve(value, subst) for value in pending.pop())
        if left is right:
            continue
        if isinstance(left, Cell) and isinstance(right, Cell):
            pending.extend([(left.rest, right.rest), (left.value, right.value)])
        elif isinstance(left, Var):
            if left != right:
                bind(left, right, subst)
        elif isinstance(right, Var):
            bind(right, left, subst)
        elif isinstance(left, Cell) or isinstance(right, Cell):
            raise Mismatch('incompatible stack heights')
        elif left != right:
            raise Mismatch(f'incompatible types: {left} and {right}')


def instance(effect):
    names = {}

    def fresh(atom):
        if isinstance(atom, Var):
            if atom not in names:
                names[atom] = var(atom.sort)
            return names[atom]
        return atom

    return tuple(map_atoms(term, {}, fresh) for term in effect)


def signature(effect):
    names = {}

    def show(atom):
        if isinstance(atom, Var):
            if atom.sort == 'row':
                return 'ρ'
            if atom not in names:
                names[atom] = f't{len(names) + 1}'
            return names[atom]
        return atom

    sides = []
    for term in effect:
        base, values = parts(term, {})
        sides.append(' '.join(map(show, [base, *values])))
    return ' -- '.join(sides)
