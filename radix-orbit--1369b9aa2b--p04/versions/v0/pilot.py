"""预试验：对相同互素分母计数，验证冷启动常常无法回本。"""
import json
from math import gcd


def compare(base, q):
    assert gcd(base, q) == 1
    value = base % q
    period = 1
    while value != 1:
        value = value * base % q
        period += 1
    # 用最朴素的穷举 φ 作原型，对比其成本下界。
    totient = sum(gcd(k, q) == 1 for k in range(1, q))
    candidate = next(k for k in range(1, totient + 1)
                     if totient % k == 0 and pow(base, k, q) == 1)
    assert period == candidate
    return dict(q=q, period=period, phi=totient, cold_gcd_calls=q-1,
                walking_transitions=period)


if __name__ == '__main__':
    print(json.dumps([compare(10, q) for q in (3, 9, 11, 27, 37, 97, 983)], indent=2))
