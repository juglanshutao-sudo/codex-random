"""Compare two common kerf shortcuts with a step-by-step full-width shop rule."""
import itertools
import json


def replay(board, pieces, kerf):
    left = board
    for piece in pieces:
        if left == piece:
            left = 0
        elif left >= piece + kerf:
            left -= piece + kerf
        else:
            return False
    return True


def run():
    errors = {"charge_every_part": [], "charge_only_between": []}
    cases = 0
    for board, kerf, count in itertools.product(range(2, 16), (0, 1, 2, 3), (1, 2, 3)):
        for pieces in itertools.combinations_with_replacement(range(1, 6), count):
            cases += 1
            truth = replay(board, pieces, kerf)
            between = sum(pieces) + (count - 1) * kerf
            rules = {"charge_every_part": between + kerf <= board, "charge_only_between": between <= board}
            for name, answer in rules.items():
                if answer != truth:
                    errors[name].append([board, kerf, pieces, truth])
            assert truth == (between == board or between + kerf <= board)
    print(json.dumps({"cases": cases, "boundary_rule_mismatches": 0, "shortcuts": {
        name: {"mismatches": len(rows), "example_board_kerf_pieces_true_fit": rows[0]}
        for name, rows in errors.items()}}, indent=2))


if __name__ == "__main__":
    run()
