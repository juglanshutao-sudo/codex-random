"""Frozen V0: one common base, two independently changed slots."""
import json


def merge(base, first, second):
    result, conflicts = {}, {}
    for field, old in base.items():
        a, b = first.get(field, old), second.get(field, old)
        if a != b and old not in (a, b):
            conflicts[field] = [old, a, b]
        else:
            result[field] = b if a == old else a
    return result, conflicts


if __name__ == '__main__':
    base = {"word.A": "gong", "I.1": "The last boat waits for the gong.",
            "II.1": "", "VII.3": "A light outlasts the gong."}
    left = {"word.A": "bell", "I.1": "We lift the little ferry bell.",
            "II.1": "Her thumb burns orange in the light."}
    right = {"word.A": "horn", "I.1": "We board beneath the fog horn.",
             "VII.3": "No light can reach the horn."}
    merged, conflicts = merge(base, left, right)
    swapped, other = merge(base, right, left)
    assert merged == swapped and set(conflicts) == set(other) == {"word.A", "I.1"}
    assert merged == {"II.1": left["II.1"], "VII.3": right["VII.3"]}
    assert all(other[key] == [old, b, a] for key, (old, a, b) in conflicts.items())
    print(json.dumps({"auto": merged, "review": conflicts}, indent=2))
