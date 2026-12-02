"""Bounded V0: seek a strict reversal among at most 100 generated 5x5 boards."""
import json
import random


def run(board, site, parallel):
    grid = [row[:] for row in board]
    grid[site[0]][site[1]] += 1
    n = len(grid)
    counts = [[0] * n for _ in grid]
    profile, lost = [], 0
    while True:
        active = [(r, c) for r in range(n) for c in range(n) if grid[r][c] >= 4]
        if not active:
            return grid, counts, lost, profile
        batch = active if parallel else active[-1:]
        profile.append(len(batch))
        for r, c in batch:
            grid[r][c] -= 4
            counts[r][c] += 1
            for y, x in ((r+1,c),(r-1,c),(r,c-1),(r,c+1)):
                if 0 <= y < n and 0 <= x < n:
                    grid[y][x] += 1
                else:
                    lost += 1


def main():
    rng = random.Random(52)
    for k in range(100):
        board = [[rng.choice([1, 2, 3, 3]) for _ in range(5)] for _ in range(5)]
        edge, core = [], []
        for r in range(5):
            for c in range(5):
                result = run(board, (r,c), True)
                serial = run(board, (r,c), False)
                assert result[:3] == serial[:3]
                assert sum(map(sum,board))+1 == sum(map(sum,result[0]))+result[2]
                stats = ([r,c], sum(result[3]), len(result[3]))
                (edge if r in (0,4) or c in (0,4) else core).append(stats)
        for a in edge:
            for b in core:
                if (a[1]-b[1])*(a[2]-b[2]) < 0:
                    print(json.dumps(dict(seed=52, boards_checked=k+1, grid=board,
                                          edge=a, interior=b), indent=2))
                    return
    raise RuntimeError("No reversal among 100 boards")


if __name__ == "__main__":
    main()
