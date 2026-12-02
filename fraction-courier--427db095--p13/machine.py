"""Plain FRACTRAN-1 machine. A program is an ordered sequence of integer pairs."""
from fractions import Fraction
import re


def load(text):
    table = []
    for line_no, line in enumerate(text.splitlines(), 1):
        token = line.partition("#")[0].strip()
        if not token:
            continue
        if not re.fullmatch(r"[0-9]+/[0-9]+", token):
            raise ValueError(f"fraction line {line_no}: expected numerator/denominator")
        p, q = map(int, token.split("/"))
        if min(p, q) < 1:
            raise ValueError(f"fraction line {line_no}: both integers must be positive")
        value = Fraction(p, q)
        table.append((value.numerator, value.denominator))
    return table


def transition(table, state):
    """Return the first applicable 1-based rule and successor, or None for halt."""
    for index, (p, q) in enumerate(table, 1):
        quotient, remainder = divmod(state, q)
        if not remainder:
            return index, quotient * p
    return None
