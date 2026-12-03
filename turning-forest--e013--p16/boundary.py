"""链上的已知答案与旋转计数。冷查询和固定 512 次混合方向查询分开记录。"""
from random import Random
from time import perf_counter

from forest import Forest, MOD


class CountedForest(Forest):
    rotations = 0

    def _rotate(self, i):
        self.rotations += 1
        super()._rotate(i)


def measure(n):
    rng = Random(20261202)
    start = perf_counter()
    forest = CountedForest([(1, 1)] * n)
    for u in range(1, n):
        assert forest.link(u, u + 1)
    before = forest.rotations
    assert forest.path(1, n) == (1, n % MOD)
    cold = forest.rotations - before
    before = forest.rotations
    scanned = 0
    for _ in range(512):
        u, v = rng.randint(1, n), rng.randint(1, n)
        length = abs(v - u) + 1
        scanned += length
        assert forest.path(u, v) == (1, length % MOD)
    mixed = forest.rotations - before
    mid = n // 2
    assert forest.cut(mid, mid + 1)
    assert forest.path(n, 1) is None
    assert forest.link(n, 1)
    assert forest.path(mid, mid + 1) == (1, n)
    elapsed = perf_counter() - start
    print(f'{n:6} {cold:9} {mixed:12} {mixed / 512:12.2f} {scanned:16} {elapsed:8.3f}')


if __name__ == '__main__':
    print('     n  cold_rot    mixed_rot  rot / query   path_nodes_sum  seconds')
    for size in (256, 1024, 4096, 16384):
        measure(size)
