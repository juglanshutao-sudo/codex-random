"""Limited pre-implementation probe on a transcribed, fixed Django 5.2 rule."""
import json


def polish(n):
    if n == 1:
        return 0
    if 2 <= n % 10 <= 4 and (n % 100 < 12 or n % 100 > 14):
        return 1
    if (n != 1 and n % 10 <= 1) or 5 <= n % 10 <= 9 or 12 <= n % 100 <= 14:
        return 2
    return 3


def rare(n):
    if n == 1:
        return 0
    if n and n % 1_000_000 == 0:
        return 1
    return 2


def witnesses(rule, inputs):
    result = {}
    for n in sorted(inputs):
        result.setdefault(rule(n), n)
    return result


if __name__ == "__main__":
    prefix = range(201)
    pl = witnesses(polish, range(102))
    assert pl == {0: 1, 1: 2, 2: 0}
    assert all(polish(n) == polish(n + 100) for n in range(2, 10_002))
    assert 1 not in witnesses(rare, prefix)
    assert witnesses(rare, (*prefix, 999_999, 1_000_000, 1_000_001))[1] == 1_000_000
    print(json.dumps({"polish_first_102": pl, "period_100_checked_pairs": 10000,
                      "rare_prefix": witnesses(rare, prefix),
                      "rare_prefix_plus_boundaries": witnesses(rare, (*prefix, 999999, 1000000, 1000001))}, indent=2))
