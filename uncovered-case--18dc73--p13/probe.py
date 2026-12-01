"""A deliberately independent baseline: list the entire small dispatch domain."""
from itertools import product
import json


def main():
    first = lambda switch, value: switch == "On"
    second = lambda switch, value: isinstance(value, list) and value[0] == "Some"
    third = lambda switch, value: switch == "On" and value == ["Some", "Off"]
    rows = []
    for switch, value in product(["Off", "On"], ["None", ["Some", "Off"], ["Some", "On"]]):
        hits = [i for i, predicate in enumerate([first, second, third], 1)
                if predicate(switch, value)]
        rows.append({"value": ["()", switch, value], "matches": hits,
                     "first": hits[0] if hits else None})
    assert [r["first"] for r in rows] == [None, 2, 2, 1, 1, 1]
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
