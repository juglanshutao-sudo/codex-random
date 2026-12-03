"""V0: compare two plausible shortcuts against small hand-worked race sheets."""
from fractions import Fraction


def probe(name, left, right, discard):
    def keys(row):
        points = list(map(Fraction, row))
        eligible = [i for i in range(len(row)) if i not in discard]
        dropped = max(eligible, key=lambda i: points[i])
        counted = [v for i, v in enumerate(points) if i != dropped]
        return sum(counted), sorted(counted), points[::-1], dropped + 1

    a, b = keys(left), keys(right)
    print(name, "discarded race numbers", a[-1], b[-1])
    for level, label in enumerate(("net", "A8.1", "A8.2"), 1):
        print(label, ("left ahead" if a[:level] < b[:level] else
                      "right ahead" if a[:level] > b[:level] else "tied"))


probe("discarded last race", ["1","2","3"], ["2","1","4"], set())
probe("retained score vector", ["1","3","6"], ["2","2","7"], set())
probe("protected penultimate DNE", ["2.5","9","4"], ["3.5","9","4"], {1})
