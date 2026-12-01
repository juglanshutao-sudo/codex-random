"""Bounded one-dimensional collision and draw-weight experiment."""
import json

DT = 1 / 120
R = 0.15
RESTITUTION = 0.88


def shoot(lies, speed):
    stones = [[name, position, 0.0] for name, position in lies]
    stones.append(["shooter", 0.0, speed])
    hits = []
    max_residual = 0.0
    for tick in range(1500):
        for stone in stones:
            slow = min(abs(stone[2]), DT)
            stone[2] -= slow if stone[2] > 0 else -slow
            stone[1] += stone[2] * DT
        for _ in range(6):
            for i, a in enumerate(stones):
                for b in stones[i+1:]:
                    normal = 1 if b[1] >= a[1] else -1
                    overlap = 2 * R - abs(b[1] - a[1])
                    if overlap <= 1e-10:
                        continue
                    a[1] -= normal * overlap / 2
                    b[1] += normal * overlap / 2
                    approach = (a[2] - b[2]) * normal
                    if approach > 1e-8:
                        impulse = approach * (1 + RESTITUTION) / 2
                        a[2] -= impulse * normal
                        b[2] += impulse * normal
                        hits.append((a[0], b[0]))
        for i, a in enumerate(stones):
            for b in stones[i+1:]:
                max_residual = max(max_residual, 2 * R - abs(a[1] - b[1]))
        if all(abs(s[2]) < 1e-8 for s in stones):
            return dict(positions={s[0]: round(s[1], 6) for s in stones}, ticks=tick+1,
                        hits=hits, max_residual=round(max_residual, 9))
    raise RuntimeError("fixture did not settle")


def run():
    results = dict(draw=shoot([], 4), hit=shoot([("red", 8)], 5.6),
                   guard=shoot([("red", 8), ("guard", 5.4)], 5.6),
                   train=shoot([("r1", 7), ("r2", 7.3)], 5.6))
    assert abs(results['draw']['positions']['shooter'] - 8) < 0.05
    assert results['hit']['positions']['red'] > 8 + 1.8 + R
    assert abs(results['hit']['positions']['shooter'] - 8) <= 1.8 + R
    assert 'guard' in results['guard']['hits'][0]
    assert results['train']['max_residual'] < 0.002
    return results


if __name__ == '__main__':
    result = run()
    assert result == run()
    print(json.dumps(result, indent=2))
