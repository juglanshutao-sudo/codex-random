"""V0. Exercise integer differential overlap before building the file reader."""
from collections.abc import Iterable


def relay(records: Iterable[tuple[int, int, list[tuple[int, int]]]]) -> list[int]:
    raw = []
    previous_position = None
    for position, absolute, runs in records:
        if previous_position is None:
            raw.append(absolute)
        elif (position, absolute) != (previous_position, raw[-1]):
            raise ValueError(f"checkpoint {position}, {absolute}")
        for difference, count_including_first in runs:
            for _ in range(count_including_first):
                raw.append(raw[-1] + difference)
        previous_position = 2000 - (len(raw) - 1)
    return raw


if __name__ == "__main__":
    records = [(2000, -4, [(2, 4)]), (1996, 4, [(-2, 3), (0, 2)]),
               (1991, -2, [(10, 2)]), (1989, 18, [])]
    values = relay(records)
    assert values == [-4, -2, 0, 2, 4, 2, 0, -2, -2, -2, 8, 18]
    print("12 raw samples:", values)
    try:
        relay([records[0], (1996, 5, records[1][2])])
    except ValueError as exc:
        print("Rejected damaged relay:", exc)
    else:
        raise AssertionError("damaged checkpoint passed")
