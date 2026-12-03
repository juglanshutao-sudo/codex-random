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


def enumerate_predictions(width, pairs, groups):
    """Count unique winners and nonunique minima directly, for every legal order."""
    if not 1 <= width <= 7:
        raise ValueError("the exhaustive oracle supports 1 to 7 constraints")
    counts = {group: {name: 0 for name, _ in profiles} for group, profiles in groups.items()}
    ties = dict.fromkeys(groups, 0)
    total = 0
    for order in permutations(range(width)):
        if not accepts(order, pairs):
            continue
        total += 1
        for group, profiles in groups.items():
            ranked = [(tuple(counts_[col] for col in order), name) for name, counts_ in profiles]
            least = min(key for key, _ in ranked)
            winners = [name for key, name in ranked if key == least]
            if len(winners) == 1:
                counts[group][winners[0]] += 1
            else:
                ties[group] += 1
    return {"admissible_orders": total, "unique_winner_orders": counts, "tied_orders": ties}
