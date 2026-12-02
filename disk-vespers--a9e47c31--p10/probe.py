"""V0 geometry spike and runnable diagnostic."""
from collections import Counter
from math import acosh
from geometry import chamber, key, placement, reflect, tile_ball


def distance(a, b):
    return acosh(1 + 2 * abs(a-b)**2 / ((1-abs(a)**2)*(1-abs(b)**2)))


if __name__ == '__main__':
    base = chamber(8, 3)
    tiles = list(tile_ball(8, 3, 12))
    print('shell sizes', sorted(Counter(t.depth for t in tiles).items()))
    print('unique chambers', len({key(t.vertices) for t in tiles}))
    edge_error = max(abs(distance(t.vertices[0],t.vertices[1])-distance(*base[:2])) for t in tiles)
    map_error = max(abs(placement(t)(a)-b) for t in tiles for a,b in zip(base,t.vertices))
    reversal = abs(reflect(reflect(.32+.19j, *base[1:]), *base[1:])-(.32+.19j))
    print(f'isometry edge error {edge_error:.2e}; placement error {map_error:.2e}; involution error {reversal:.2e}')
    assert edge_error < 1e-8 and map_error < 1e-8 and reversal < 1e-10
