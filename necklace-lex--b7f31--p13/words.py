"""Algorithms on finite words over a totally ordered alphabet."""


def least_shift(word):
    """Find the least index attaining the least rotation by eliminating candidates."""
    size = len(word)
    left, right, matched = 0, 1, 0
    while left < size and right < size and matched < size:
        a = word[(left + matched) % size]
        b = word[(right + matched) % size]
        if a == b:
            matched += 1
            continue
        # Every candidate in the losing block has the same comparison witness.
        if a > b:
            left += matched + 1
            if left == right:
                left += 1
        else:
            right += matched + 1
            if left == right:
                right += 1
        matched = 0
    return min(left, right)


def root_length(word):
    """Compute the least full-repeat length from the longest proper border."""
    if not word:
        return 0
    borders = [0] * len(word)
    for end in range(1, len(word)):
        length = borders[end - 1]
        while length and word[end] != word[length]:
            length = borders[length - 1]
        if word[end] == word[length]:
            length += 1
        borders[end] = length
    step = len(word) - borders[-1]
    return step if len(word) % step == 0 else len(word)


def factor_runs(word):
    """Duval decomposition, encoded by factor width and consecutive multiplicity."""
    start = 0
    runs = []
    while start < len(word):
        compare, scan = start, start + 1
        while scan < len(word) and word[compare] <= word[scan]:
            compare = start if word[compare] < word[scan] else compare + 1
            scan += 1
        width = scan - compare
        count = (compare - start) // width + 1
        runs.append([width, count])
        start += width * count
    return runs
