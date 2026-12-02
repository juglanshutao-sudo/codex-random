"""Exact cost distribution for three keys, a fixed histogram and rotation price."""
import argparse
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import json


def analyze(counts, price):
    if len(counts) != 3 or any(type(n) is not int or n < 0 for n in counts):
        raise ValueError('请给出 0、1、2 三个键各自的非负整数访问次数')
    length = sum(counts)
    if length > 48 or price < 0:
        raise ValueError('本实现支持总长度 0–48、非负旋转价格')
    fixed = 2 * counts[0] + counts[1] + 2 * counts[2]

    @lru_cache(maxsize=None)
    def distribution(remaining, root):
        if not any(remaining):
            return {0: 1}
        totals = Counter()
        for key, copies in enumerate(remaining):
            if not copies:
                continue
            rest = list(remaining)
            rest[key] -= 1
            distance = abs(key - root)
            for rotations, orders in distribution(tuple(rest), key).items():
                totals[rotations + distance] += orders
        return totals

    frequencies = distribution(tuple(counts), 1)
    verdicts = {'win': 0, 'tie': 0, 'loss': 0}
    histogram = []
    for rotations, orders in sorted(frequencies.items()):
        cost = length + (1 + price) * rotations
        outcome = 'tie' if cost == fixed else ('win' if cost < fixed else 'loss')
        verdicts[outcome] += orders
        histogram.append(dict(rotations=rotations, orders=orders, cost=str(cost)))
    distribution.cache_clear()
    return dict(counts=list(counts), rotation_price=str(price), fixed=fixed,
                orders=sum(frequencies.values()), verdicts=verdicts, histogram=histogram)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('counts', nargs=3, type=int, help='键 0、1、2 的访问次数')
    parser.add_argument('--price', default='1', help='旋转单价，如 5/3')
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.counts, Fraction(args.price)), indent=2))
    except (ValueError, ZeroDivisionError) as error:
        parser.error(str(error))
