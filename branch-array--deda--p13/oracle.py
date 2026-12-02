"""Flat three-way merge specification, independent of the persistent tree."""
def oracle(base, left, right):
    merged = list(base)
    conflicts = []
    for i, before in enumerate(base):
        changes = {left[i], right[i]} - {before}
        if len(changes) == 1:
            merged[i] = changes.pop()
        elif len(changes) == 2:
            conflicts.append(i)
    return merged, conflicts
