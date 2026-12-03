"""Independent exhaustive tree of a difference played as two boards.

No production algebra, canonicalization, comparisons, transposition cache or
alpha-beta pruning. Every edge advances exactly one of the original boards.
"""
def difference_tree(nodes, g, h):
    visits = 0

    def wins_left(a, b, left_turn):
        nonlocal visits
        visits += 1
        own, mirrored = (0, 1) if left_turn else (1, 0)
        scores = [wins_left(x, b, not left_turn) for x in nodes[a][own]]
        scores.extend(wins_left(a, y, not left_turn) for y in nodes[b][mirrored])
        return any(scores) if left_turn else all(scores)

    first = wins_left(g, h, True)
    second = wins_left(g, h, False)
    return {(True, True): '>', (True, False): '||', (False, True): '=',
            (False, False): '<'}[first, second], visits
