"""A hand-sized feasibility spike, independent of the production search."""
from itertools import product

# A is flexible (2 credits), B is fall-only (3), C follows B in spring (2).
def enumerate_assignments():
    for a, b, c in product(range(1, 5), repeat=3):
        if b % 2 != 1 or c % 2 != 0 or c <= b:
            continue
        if all(sum(w for t, w in [(a, 2), (b, 3), (c, 2)] if t == i) <= 4
               for i in range(1, 5)):
            yield (a, b, c)


if __name__ == "__main__":
    solutions = sorted(enumerate_assignments(), key=lambda a: (max(a), a))
    greedy = (1, 3, 4)
    assert solutions[0] == (2, 1, 2) and greedy in solutions
    print("Enumeration over 4^3 assignments: best", solutions[0], "ends term 2.")
    print("Fill alphabetically:", greedy, "ends term 4. Capacity 4, no concurrent prerequisites.")
