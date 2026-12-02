"""V0: enumerate every relation on three binary columns without using a chase."""
from itertools import combinations, product


def probe():
    universe = list(product(range(2), repeat=3))
    for fd in (None, (0, 1), (1, 2)):
        legal = lossy = 0
        example = None
        for count in range(len(universe) + 1):
            for rows in combinations(universe, count):
                if fd and any(x[fd[0]] == y[fd[0]] and x[fd[1]] != y[fd[1]]
                              for x, y in combinations(rows, 2)):
                    continue
                legal += 1
                ab = {r[:2] for r in rows}
                bc = {r[1:] for r in rows}
                joined = {(a, b, c) for a, b in ab for k, c in bc if b == k}
                surplus = sorted(joined - set(rows))
                if surplus:
                    lossy += 1
                    if example is None:
                        example = (list(rows), surplus)
        print(f"fd={fd} legal={legal} joins_with_extra={lossy} first={example}")


if __name__ == "__main__":
    probe()
