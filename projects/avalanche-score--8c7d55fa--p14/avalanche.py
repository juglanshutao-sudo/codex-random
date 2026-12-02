"""Finite open sandpile, clocked one synchronous firing per eligible site."""
import random


def settle(grid):
    n = len(grid)
    mass = sum(map(sum, grid))
    waves = []
    while True:
        sites = [y*n+x for y, row in enumerate(grid)
                 for x, height in enumerate(row) if height >= 4]
        if not sites:
            return waves
        lost = 0
        for site in sites:
            y, x = divmod(site, n)
            grid[y][x] -= 4
            for ny, nx in ((y-1,x), (y+1,x), (y,x-1), (y,x+1)):
                if 0 <= ny < n and 0 <= nx < n:
                    grid[ny][nx] += 1
                else:
                    lost += 1
        waves.append(dict(sites=sites, lost=lost, before=mass, after=mass-lost))
        mass -= lost


def initial_bed(n, seed):
    rng = random.Random(seed)
    return [[2 + (rng.random() < 0.40) for _ in range(n)] for _ in range(n)]
