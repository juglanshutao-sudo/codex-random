"""Produce a word-level proof of Knuth equivalence via the row-reading word."""

from itertools import zip_longest

from tableau import forward


def normalization_moves(word):
    """Rewrite a word to its tableau's bottom-to-top row-reading word."""
    moves = []

    def process(event, p, q):
        # Before insertion, the processed prefix is the row-reading word.
        # In that prefix each bumped row R lies directly left of its input x.
        end = event["step"] - 1
        for r, c, _, _ in event["route"][:-1]:
            start = end - len(p[r-1])
            pivot = start + c - 1
            # R x -> ... b x suffix. Move x left across the suffix after b.
            for index in range(end, pivot+1, -1):
                moves.append([index-1, "K2"])
            # ... b x -> b R'. Move b left across the prefix before b.
            for index in range(pivot, start, -1):
                moves.append([index, "K1"])
            end = start

    forward(word, process)
    return moves


def compare(left, right, with_moves=False):
    """Compare P, giving a distinguishable cell or a common normal word."""
    left_p, _ = forward(left)
    right_p, _ = forward(right)
    if left_p != right_p:
        for r, (a, b) in enumerate(zip_longest(left_p, right_p, fillvalue=[]), 1):
            for c, (x, y) in enumerate(zip_longest(a, b), 1):
                if x != y:
                    return {"equivalent": False, "different_cell": [r, c], "left": x, "right": y}
    normal = [symbol for row in reversed(left_p) for symbol in row]
    result = {"equivalent": True, "shape": list(map(len, left_p)), "normal_word": normal}
    if with_moves:
        moves = []
        if left != right:
            left_path, right_path = normalization_moves(left), normalization_moves(right)
            # Omit the shared suffix: those transitions would immediately undo themselves.
            while left_path and right_path and left_path[-1] == right_path[-1]:
                left_path.pop()
                right_path.pop()
            moves = left_path + right_path[::-1]
        result["moves"] = moves
    return result
