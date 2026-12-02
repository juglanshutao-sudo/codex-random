"""Strong Kleene truth values for the supported SQL fragment."""
from enum import Enum
import operator


class Truth(Enum):
    F = "FALSE"
    U = "UNKNOWN"
    T = "TRUE"


def truth(value):
    if value is None:
        return Truth.U
    return Truth.T if value else Truth.F


def negate(value):
    return {Truth.F: Truth.T, Truth.T: Truth.F, Truth.U: Truth.U}[value]


def conjunction(a, b):
    if Truth.F in (a, b):
        return Truth.F
    return Truth.U if Truth.U in (a, b) else Truth.T


def disjunction(a, b):
    if Truth.T in (a, b):
        return Truth.T
    return Truth.U if Truth.U in (a, b) else Truth.F


COMPARISONS = {"=": operator.eq, "<>": operator.ne, "!=": operator.ne,
               "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def compare(op, a, b):
    if None in (a, b):
        return Truth.U
    return truth(COMPARISONS[op](a, b))
