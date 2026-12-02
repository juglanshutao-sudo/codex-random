"""A constructive counterexample to assigning a clock difference to the last move."""
import json


def play(times):
    clock = 60
    clocks = []
    for elapsed in times:
        clock += 2 - elapsed
        clocks.append(clock)
    return clocks


if __name__ == "__main__":
    histories = [[3, 4, 8, 1], [3, 9, 3, 1]]
    clocks = [play(times) for times in histories]
    seen = [[moves[i] for i in (0, 2, 3)] for moves in clocks]
    assert seen[0] == seen[1] == [59, 51, 52]
    aggregate = seen[0][0] + 2 * 2 - seen[0][1]
    assert aggregate == 12
    print(json.dumps(dict(elapsed=histories, full_clocks=clocks,
                          observed=seen, interval_moves=[2, 3], interval_seconds=aggregate), indent=2))
