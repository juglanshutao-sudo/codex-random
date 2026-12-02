"""Independent, hand-lowered two-spill counterexample (three registers total)."""
from itertools import product


def machine(a, b, keep, second):
    regs = [keep, 0, 0]
    stack = [a, b]
    regs[1] = stack[0]
    regs[second] = stack[1]
    regs[1] = (regs[1] - regs[second]) & 255
    return (regs[0] + regs[1]) & 255


if __name__ == "__main__":
    cases = list(product(range(-4, 4), repeat=3))
    for second in [1, 2]:
        failures = [(a, b, k) for a, b, k in cases
                    if machine(a, b, k, second) != ((k + a - b) & 255)]
        print(f"reload r1,r{second}: {len(failures)} failures / {len(cases)}")
        if failures:
            a, b, k = failures[0]
            print(f"first {a,b,k}: got {machine(a,b,k,second)} expected {(k+a-b)&255}")
    assert machine(7, 3, 11, 2) == 15 and machine(7, 3, 11, 1) != 15
