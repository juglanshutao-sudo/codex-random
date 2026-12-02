"""Timing alone can encode two incompatible partitions of the same observations."""
from itertools import combinations


def witness():
    times = [1700, 1900, 3800, 3920]
    intents = [[0, 0, 1, 1], [0, 1, 1, 1]]
    gap = [0]
    for start, end in zip(times, times[1:]):
        gap.append(gap[-1] + (end - start >= 1800))
    clock = [t // 1800 for t in times]
    rows = []
    for world, truth in enumerate(intents):
        for method, groups in [('gap', gap), ('clock', clock)]:
            false_split = false_merge = 0
            for i, j in combinations(range(len(times)), 2):
                false_split += truth[i] == truth[j] and groups[i] != groups[j]
                false_merge += truth[i] != truth[j] and groups[i] == groups[j]
            rows.append((world, method, truth, groups, false_split, false_merge))
    return times, rows


if __name__ == '__main__':
    times, rows = witness()
    print('times', times)
    print('world method truth predicted false_split_pairs false_merge_pairs')
    for row in rows:
        print(*row)
    assert rows[0][-2:] == (0, 0) and rows[2][-2:] == (2, 1)
