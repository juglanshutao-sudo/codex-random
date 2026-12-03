"""Both named occurrences must be findable in the original event sequences."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heaptrace import compare, verify


def test(left, right, relation, expected):
    report = compare(left, right, relation)
    assert report["proof"]["source_events"] == expected
    verify(left, right, relation, report)
    for row in expected:
        for side, word in (("left", left), ("right", right)):
            index = row[side + "_index"]
            if index is None:
                assert word.count(row["letter"]) < row["occurrence"]
            else:
                assert word[index] == row["letter"]
                assert word[:index+1].count(row["letter"]) == row["occurrence"]
    legacy = deepcopy(report)
    legacy["format"] = "heaptrace/1"
    del legacy["proof"]["source_events"]
    verify(left, right, relation, legacy)
    for bad_value in (True, -1, len(left)):
        broken = deepcopy(report)
        broken["proof"]["source_events"][0]["left_index"] = bad_value
        try:
            verify(left, right, relation, broken)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted forged location {bad_value}")
    print(f"{''.join(left)!r} -> {''.join(right)!r}: {expected}")


if __name__ == "__main__":
    relation = {"a": {"u"}, "b": {"u"}, "u": {"a", "b"}}
    test(list("aubuab"), list("uaubba"), relation, [
        {"letter": "a", "occurrence": 2, "left_index": 4, "right_index": 5},
        {"letter": "b", "occurrence": 2, "left_index": 5, "right_index": 4}])
    test(list("auua"), list("uau"), relation, [
        {"letter": "a", "occurrence": 2, "left_index": 3, "right_index": None}])
    test([], list("u"), relation, [
        {"letter": "u", "occurrence": 1, "left_index": None, "right_index": 0}])
    print("read legacy format=passed; edited locations rejected=9")
