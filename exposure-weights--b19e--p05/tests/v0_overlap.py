"""Core feasibility on 3,000 independent reference intersections."""
import random
import sys
from decimal import Decimal as D
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from intervals import Coverage

rng = random.Random(3015)
tests = 0
for _ in range(100):
    intervals = []
    points = set()
    for _ in range(20):
        start = rng.randrange(-10, 40)
        stop = start + rng.randrange(12)
        points.update(range(start, stop))
        intervals.append((D(start), D(stop)))
    model = Coverage(intervals)
    for _ in range(30):
        a = rng.randrange(-20, 60)
        b = a + rng.randrange(1, 16)
        assert model.seconds(D(a), D(b)) == len(points.intersection(range(a,b)))
        tests += 1
origin = D('58000.123456789')
second_epoch = origin + D('1')
# Offsets in another reference day and another clock unit; retain 100 ns.
start = (second_epoch-origin)*86400 + D('-86.3999999999')*1000
assert start == D('0.0000001')
model = Coverage([(start, D('1.0000001')), (D('.5'), D('1.5'))])
assert model.seconds(D(0), D(2)) == D('1.4999999')
print(f"PASS {tests} grid-oracle comparisons and split-epoch 100 ns invariant")
