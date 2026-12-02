"""V0 oracle: fit signal, offset and slope by rational normal equations."""
from fractions import Fraction as F


def fit_signal(times, signs, readings):
    design = [(F(s), F(1), F(t)) for s, t in zip(signs, times, strict=True)]
    columns = list(zip(*design))
    dot = lambda a, b: sum(x*y for x, y in zip(a, b, strict=True))
    system = [[dot(u, v) for v in columns] + [dot(u, readings)] for u in columns]
    for k in range(3):
        pivot = next(i for i in range(k, 3) if system[i][k])
        system[k], system[pivot] = system[pivot], system[k]
        scale = system[k][k]
        system[k] = [x / scale for x in system[k]]
        for i in range(3):
            if i != k:
                scale = system[i][k]
                system[i] = [x - scale*y for x, y in zip(system[i], system[k])]
    return system[0][-1]


if __name__ == "__main__":
    signs = (1, -1, -1, 1)
    for times in [(0, 1, 2, 3), (0, 1, 2, 4)]:
        weights = [fit_signal(times, signs, [int(j == i) for j in range(4)])
                   for i in range(4)]
        print("t =", times, "weights =", ", ".join(map(str, weights)))
        print("linear moment =", sum(t*w for t, w in zip(times, weights)),
              "quadratic moment =", sum(t*t*w for t, w in zip(times, weights)),
              "variance factor =", sum(w*w for w in weights))
