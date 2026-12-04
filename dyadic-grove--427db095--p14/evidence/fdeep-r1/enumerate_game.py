"""An exhaustive, standalone oracle for the two P14 Red-Blue Hackenbush trees."""

from fractions import Fraction
from functools import cache
from math import ceil, floor


# Edge names in the report are independent of a solver's generated identifiers.
EDGES = {
    "T": ("B", "ground", "joint"),
    "U": ("B", "joint", "blue_tip"),
    "L": ("R", "joint", "red_tip"),
    "A": ("R", "ground", "balance_tip"),
}
ORIGINAL = frozenset("TUL")
BALANCED = frozenset("TULA")
OPPONENT = {"B": "R", "R": "B"}


def cut(position, name):
    remaining = position - {name}
    reached = {"ground"}
    while True:
        neighbors = set(reached)
        for edge in remaining:
            _, first, second = EDGES[edge]
            if first in reached or second in reached:
                neighbors.update((first, second))
        if neighbors == reached:
            break
        reached = neighbors
    return frozenset(edge for edge in remaining if EDGES[edge][1] in reached)


def moves(position, player):
    return [(name, cut(position, name)) for name in EDGES
            if name in position and EDGES[name][0] == player]


def reachable(root):
    # Keep actual turns while traversing, and allow either color to start.
    pending = [(root, player) for player in OPPONENT]
    seen = set()
    while pending:
        position, turn = pending.pop()
        if (position, turn) in seen:
            continue
        seen.add((position, turn))
        pending.extend((child, OPPONENT[turn]) for _, child in moves(position, turn))
    return {position for position, _ in seen}


@cache
def can_win(position, player):
    return any(not can_win(child, OPPONENT[player]) for _, child in moves(position, player))


def simplest(left, right):
    """First dyadic denominator with a number strictly between the options."""
    low = max(left, default=None)
    high = min(right, default=None)
    assert low is None or high is None or low < high
    if (low is None or low < 0) and (high is None or 0 < high):
        return Fraction(0)
    denominator = 1
    while True:
        if low is not None and low >= 0:
            candidate = Fraction(floor(low * denominator) + 1, denominator)
            if high is None or candidate < high:
                return candidate
        else:
            candidate = Fraction(ceil(high * denominator) - 1, denominator)
            if low is None or low < candidate:
                return candidate
        denominator *= 2


@cache
def value(position):
    left = [value(child) for _, child in moves(position, "B")]
    right = [value(child) for _, child in moves(position, "R")]
    return simplest(left, right)


def names(edges):
    return "".join(name for name in EDGES if name in edges) or "-"


def describe_turn(position, player):
    options = moves(position, player)
    winning = [edge for edge, child in options if not can_win(child, OPPONENT[player])]
    optimal = winning or [edge for edge, _ in options]
    winner = player if can_win(position, player) else OPPONENT[player]
    return f"{winner} {','.join(optimal) or '-'}"


def main():
    original, balanced = reachable(ORIGINAL), reachable(BALANCED)
    positions = original | balanced
    assert len(original) == 5 and len(balanced) == 9 and len(positions) == 10
    assert original - balanced == {frozenset("TU")}
    assert value(ORIGINAL) == 1 and value(BALANCED) == 0
    print("Regenerate with `python3 enumerate_game.py`.")
    print("T=blue trunk, U=blue bud, L=red leaf, A=independent grounded red edge.")
    print("A dash is the empty board or an empty list of cuts. B=Blue, R=Red.")
    print("Each turn column gives the winner and all outcome-optimal first cuts.")
    print("When defeat is forced every legal cut ties. With no legal cut the mover loses.")
    print("The first column identifies which fixtures can reach that board.")
    print("Reaching TU from TULA would require two consecutive Red turns to cut L and A.")
    print(f"With alternating play and either starter, {len(original)} boards are reachable from the original")
    print(f"and {len(balanced)} from the balanced fixture.\n")
    print("boards   state  value  Blue starts  Red starts")
    for position in sorted(positions, key=lambda p: ("A" in p, len(p), names(p))):
        score = value(position)
        assert can_win(position, "B") == (score > 0)
        assert can_win(position, "R") == (score < 0)
        if position in original and position in balanced:
            source = "both"
        elif position in original:
            source = "original"
        else:
            source = "balanced"
        print(f"{source:<8} {names(position):<5} {str(score):>5}  "
              f"{describe_turn(position, 'B'):<11}  {describe_turn(position, 'R')}")
    print("\nValue proof")
    print("{Blue options | Red options} gives the simplest separating dyadic.")
    print("empty=0, T={0|}=1, TU={0,1|}=2, TL={0|1}=1/2.")
    print("TUL={0,1/2|2}=1. Blue wins moving first (T or U), and wins after Red's forced L.")
    print("A={|0}=-1. A shares only ground with TUL, so TULA=TUL+A=0.")
    print("At TULA, Blue's T gives -1 and U gives -1/2. Red's L and A each give +1.")
    print("Thus the second player wins at TULA. At TUL, U has higher option value than T,")
    print("but both force a Blue win. The table ranks options by win/loss only.")


if __name__ == "__main__":
    main()
