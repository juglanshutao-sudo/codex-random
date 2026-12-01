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


def walk(term, subst):
    term = resolve(term, subst)
    if isinstance(term, Cell):
        return Cell(walk(term.rest, subst), walk(term.value, subst))
    return term


def contains(term, needle, subst):
    term = resolve(term, subst)
    if isinstance(term, Cell):
        return contains(term.rest, needle, subst) or contains(term.value, needle, subst)
    return term == needle


def unify(left, right, subst):
    left, right = resolve(left, subst), resolve(right, subst)
    if left == right:
        return
    if isinstance(left, Var):
        if contains(right, left, subst):
            raise Mismatch('incompatible stack heights (cyclic stack row)')
        subst[left] = right
    elif isinstance(right, Var):
        unify(right, left, subst)
    elif isinstance(left, Cell) and isinstance(right, Cell):
        unify(left.value, right.value, subst)
        unify(left.rest, right.rest, subst)
    else:
        raise Mismatch(f'incompatible types: {left} and {right}')


def instance(effect):
    names = {}

    def fresh(term):
        if isinstance(term, Cell):
            return Cell(fresh(term.rest), fresh(term.value))
        if isinstance(term, Var):
            if term not in names:
                names[term] = var(term.sort)
            return names[term]
        return term

    return tuple(fresh(term) for term in effect)


def signature(effect):
    names = {}

    def show(term):
        if isinstance(term, Cell):
            return show(term.rest) + ' ' + show(term.value)
        if isinstance(term, Var):
            if term.sort == 'row':
                return 'ρ'
            if term not in names:
                names[term] = f't{len(names) + 1}'
            return names[term]
        return term

    return ' -- '.join(show(term) for term in effect)
