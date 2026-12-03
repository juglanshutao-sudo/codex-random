"""原型：一次递归聚合同时计算路径两个方向，逐点执行作独立校验。"""
from itertools import permutations

P = 998244353
IDENTITY = (1, 0)


def then(first, second):
    a, b = first
    c, d = second
    return (c * a) % P, (c * b + d) % P


def both(path):
    if not path:
        return IDENTITY, IDENTITY
    mid = len(path) // 2
    lf, lr = both(path[:mid])
    rf, rr = both(path[mid + 1:])
    return then(then(lf, path[mid]), rf), then(then(rr, path[mid]), lr)


def direct(path, x):
    for a, b in path:
        x = (a * x + b) % P
    return x


if __name__ == '__main__':
    base = [(2, 1), (3, 2), (1, 4)]
    forward, reverse = both(base)
    print(f'path=1,2,3 affine={forward} x=1 value={direct(base, 1)}')
    print(f'path=3,2,1 affine={reverse} x=1 value={direct(base[::-1], 1)}')
    assert direct(base, 1) == 15 and direct(base[::-1], 1) == 35
    count = 0
    for length in range(6):
        for order in permutations(base + [(0, -9), (-3, 7)], length):
            for affine, path in zip(both(order), (order, order[::-1])):
                for x in (0, 1, 17, P - 1):
                    a, b = affine
                    assert (a * x + b) % P == direct(path, x)
                    count += 1
    print(f'checked={count} mismatch=0')
