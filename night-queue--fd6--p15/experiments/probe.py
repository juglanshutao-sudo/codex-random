"""V0 probe: same visited set and endpoint can require two resource labels."""
import itertools


def walk(path):
    positions = {"start": 0, "A": 1, "B": -2, "C": 3, "D": 6}
    now, slew, previous = 0, 0, "start"
    for target in path:
        leg = abs(positions[previous] - positions[target])
        now = max(now + leg, 10 if target == "B" else 0) + 1
        slew += leg
        previous = target
    return now, slew


if __name__ == "__main__":
    for order in itertools.permutations("AB"):
        route = "".join(order) + "C"
        finish, slew = walk(route)
        extended_finish, extended_slew = walk(route + "D")
        print(f"{route}: finish={finish}, slew={slew}; with D: "
              f"finish={extended_finish}, slew={extended_slew}, fits cap 10={extended_slew <= 10}")
    assert walk("ABC") == (17, 9) and walk("BAC") == (18, 7)
    assert walk("ABCD")[1] > 10 >= walk("BACD")[1]
