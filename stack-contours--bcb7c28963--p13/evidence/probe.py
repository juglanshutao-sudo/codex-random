"""V0: enumerate every child order for a noncommutative tree."""
from fractions import Fraction
from itertools import product

tree = ("/", 48, ("-", 11, ("/", 12, 3)))


def schedules(node):
    if type(node) is int:
        yield [node]
        return
    op, left, right = node
    for first, second in product(schedules(left), schedules(right)):
        yield first + second + [op]
        yield second + first + ["r" + op]


for code in schedules(tree):
    stack = []
    peak = 0
    for inst in code:
        if type(inst) is int:
            stack.append(Fraction(inst))
        else:
            b, a = stack.pop(), stack.pop()
            if inst.startswith("r"):
                a, b = b, a
            stack.append(a / b if inst.endswith("/") else a - b)
        peak = max(peak, len(stack))
    assert stack == [Fraction(48, 7)]
    print(f"{str(code):42} slots={peak}  result={stack[0]}")
