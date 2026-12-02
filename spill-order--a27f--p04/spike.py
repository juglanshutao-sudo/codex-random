"""Hand-assembled two-register subtraction witness for the V0 feasibility check."""

def run(code):
    registers = [None, None]
    stack = []
    accesses = 0
    for op, *args in code:
        r = args[0]
        if op == "const":
            registers[r] = args[1]
        elif op == "push":
            stack.append(registers[r])
            accesses += 1
        elif op == "pop":
            registers[r] = stack.pop()
            accesses += 1
        elif op == "sub":
            registers[r] = (registers[args[1]] - registers[args[2]]) % 2**32
    assert not stack
    return registers[0], accesses


if __name__ == "__main__":
    left_first = [("const", 0, 10), ("push", 0), ("const", 0, 7), ("const", 1, 2),
                  ("sub", 0, 0, 1), ("pop", 1), ("sub", 0, 1, 0)]
    right_first = [("const", 0, 7), ("const", 1, 2), ("sub", 1, 0, 1),
                   ("const", 0, 10), ("sub", 0, 0, 1)]
    print("K=2, 10 - (7 - 2), columns = value, stack accesses")
    print("left-first ", *run(left_first))
    print("right-first", *run(right_first))
    assert run(left_first) == (5, 2)
    assert run(right_first) == (5, 0)
