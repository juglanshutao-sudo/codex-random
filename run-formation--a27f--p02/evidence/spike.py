"""Slow reference that chooses the next eligible record by a full scan."""
from itertools import islice


def reference_runs(keys, slots):
    source = iter((key, index) for index, key in enumerate(keys))
    buffer = list(islice(source, slots))
    runs = []
    current = []
    while buffer:
        eligible = [item for item in buffer if not current or item >= current[-1]]
        if not eligible:
            runs.append(current)
            current = []
            continue
        item = min(eligible)
        current.append(item)
        buffer.remove(item)
        incoming = next(source, None)
        if incoming is not None:
            buffer.append(incoming)
    if current:
        runs.append(current)
    return runs


if __name__ == "__main__":
    inputs = [
        ([5, 2, 4, 1, 3, 0], [[2, 4, 5], [1, 3], [0]]),
        ([2, 2, 2, 2], [[2, 2, 2, 2]]),
        ([5, 4, 3, 2, 1], [[4, 5], [2, 3], [1]]),
    ]
    for keys, expected in inputs:
        actual = reference_runs(keys, 2)
        assert [[key for key, _ in run] for run in actual] == expected
        assert sorted(item for run in actual for item in run) == sorted(
            (key, index) for index, key in enumerate(keys)
        )
        print(keys, "=>", actual)
