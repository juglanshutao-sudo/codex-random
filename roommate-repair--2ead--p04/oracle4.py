"""Ground truth on labelled four-person profiles, using unrestricted adjacent swaps."""
from collections import deque
from itertools import permutations, product

PEOPLE = tuple(range(4))
ROWS = [tuple(permutations(j for j in PEOPLE if i != j)) for i in PEOPLE]
MATES = ((1, 0, 3, 2), (2, 3, 0, 1), (3, 2, 1, 0))
STATES = tuple(product(range(6), repeat=4))


def unpack(state):
    return tuple(ROWS[i][row] for i, row in enumerate(state))


def stable(rows, mates):
    """Read down each list until the mate. Test the reverse desire independently."""
    for person, row in enumerate(rows):
        for other in row:
            if other == mates[person]:
                break
            if rows[other].index(person) < rows[other].index(mates[other]):
                return False
    return True


def row_steps(i, row_number):
    row = ROWS[i][row_number]
    return tuple(ROWS[i].index(order) for order in
                 ((row[1], row[0], row[2]), (row[0], row[2], row[1])))


def distances(matchings):
    steps = [[row_steps(i, k) for k in range(6)] for i in PEOPLE]
    distance = {state: 0 for state in STATES
                if any(stable(unpack(state), m) for m in matchings)}
    queue = deque(distance)
    while queue:
        state = queue.popleft()
        for i in PEOPLE:
            for neighbor_row in steps[i][state[i]]:
                neighbor = state[:i] + (neighbor_row,) + state[i + 1:]
                if neighbor not in distance:
                    distance[neighbor] = distance[state] + 1
                    queue.append(neighbor)
    return distance
