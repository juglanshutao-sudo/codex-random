"""在有理数域分离持久声明的行空间与目标差额，给内核提供候选整数见证。"""
from fractions import Fraction
from math import gcd, lcm
from kernel import balance, obstruction, weighted_obstruction


def reduce_row(entries, basis):
    row = {name: Fraction(value) for name, value in entries.items() if value}
    while row:
        lead = min(row)
        if lead not in basis:
            break
        factor = row[lead]
        for name, value in basis[lead].items():
            new = row.get(name, 0) - factor * value
            if new:
                row[name] = new
            else:
                row.pop(name, None)
    return row


def separating_weights(rows, difference):
    basis = {}
    for entries in rows:
        row = reduce_row(entries, basis)
        if row:
            pivot = min(row)
            coefficient = row[pivot]
            basis[pivot] = {name: value / coefficient for name, value in row.items()}

    remainder = reduce_row(difference, basis)
    if not remainder:
        return None

    # 设差额行的首个自由坐标为 1，其余自由坐标为 0。回代得到
    # 正交于所有持久行的向量；更靠后的主元不影响这个自由坐标。
    free = min(remainder)
    weights = {free: Fraction(1)}
    for pivot in sorted(basis, reverse=True):
        value = -sum(x * weights.get(name, 0) for name, x in basis[pivot].items() if name != pivot)
        if value:
            weights[pivot] = value
    denominator = lcm(*(x.denominator for x in weights.values()))
    integers = {name: int(x * denominator) for name, x in weights.items()}
    divisor = gcd(*integers.values())
    if integers[min(integers)] < 0:
        divisor = -divisor
    return {name: integers[name] // divisor for name in sorted(integers)}


def find_obstruction(problem):
    difference = balance(problem.goal)
    for ty in problem.linear.values():
        difference.subtract(balance(ty))
    if not any(difference.values()):
        return None
    rows = [balance(ty) for ty in problem.keep.values()]
    for name in sorted(difference):
        if difference[name] and all(not row[name] for row in rows):
            return obstruction(problem, name)
    weights = separating_weights(rows, difference)
    if weights:
        return weighted_obstruction(problem, weights)
    return None
