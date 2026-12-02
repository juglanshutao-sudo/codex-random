"""Exact-rational prototype for a single balanced p × r design."""
from fractions import Fraction as Q


def components(scores):
    n, r = len(scores), len(scores[0])
    row = [Q(sum(x), r) for x in scores]
    col = [Q(sum(x), n) for x in zip(*scores)]
    grand = sum(row) / n
    mse = sum((x - row[i] - col[j] + grand) ** 2
              for i, values in enumerate(scores) for j, x in enumerate(values)) / ((n-1)*(r-1))
    ms_subject = r * sum((x-grand)**2 for x in row) / (n-1)
    ms_rater = n * sum((x-grand)**2 for x in col) / (r-1)
    return (ms_subject-mse)/r, (ms_rater-mse)/n, mse


if __name__ == '__main__':
    v = components([[0, 2], [2, 4], [4, 6]])
    assert v == (4, 2, 0)
    for k in [1, 2, 4]:
        p, r, e = v
        print(k, p/(p+e/k), p/(p+(r+e)/k))
    raw = components([[0, 2], [2, 0]])
    assert raw == (-2, -2, 4)
    print("checkerboard raw", *(str(x) for x in raw))
