"""Independent factorial oracle over numeric profiles. No imports from the solver."""

from itertools import permutations


def accepts(order, pairs):
    for winner, rival in pairs:
        for col in order:
            if winner[col] != rival[col]:
                if winner[col] > rival[col]:
                    return False
                break
        else:
            return False
    return True


def first_order(width, pairs):
    if not 1 <= width <= 7:
        raise ValueError("the exhaustive oracle supports 1 to 7 constraints")
    return next((order for order in permutations(range(width)) if accepts(order, pairs)), None)
