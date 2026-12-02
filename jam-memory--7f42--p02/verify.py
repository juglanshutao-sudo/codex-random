"""Cross-check compiled synchronous trajectories against a scalar implementation."""
from src.engine import Ring
from src.reference import smoke, step


def draws(seed):
    mask = (1 << 64) - 1
    while True:
        seed = (seed + 0x9E3779B97F4A7C15) & mask
        z = seed
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
        yield ((z ^ (z >> 31)) >> 11) * 2**-53


def check(engine, length, n, clustered, moving, stopped):
    rng = draws(903)
    pos = list(range(n)) if clustered else [i * length // n for i in range(n)]
    vel = [0] * n if clustered else [min(5, ((pos[(i+1) % n]-x) % length or length)-1)
                                     for i, x in enumerate(pos)]
    travel, raster = engine.run(length, n, 5, 70, 903, moving, stopped, clustered, trace=True)
    for t in range(len(travel)):
        pos, vel = step(pos, vel, length, 5, moving, stopped, [next(rng) for _ in range(n)])
        assert sum(vel) == travel[t] and len(set(pos)) == n
        assert raster[t].astype(bool).sum() == n
        assert all(raster[t,x] == v+1 for x, v in zip(pos, vel))


if __name__ == "__main__":
    smoke()
    engine = Ring()
    for length, n in [(1, 1), (9, 1), (23, 7), (23, 22), (23, 23)]:
        for clustered in (False, True):
            for moving, stopped in [(0,0), (.02,.02), (.02,.5), (1,1)]:
                check(engine, length, n, clustered, moving, stopped)
    print("40 matched scalar trajectories, 2800 exact raster and conservation checks")
