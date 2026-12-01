"""Exhaust the six streams of three distinct keys for a two-row order witness."""
import itertools

from study import Sketch


def traces():
    mapping = {"A": (0, 0), "B": (1, 1), "C": (0, 1)}
    for permutation in itertools.permutations(mapping):
        sketches = [Sketch(2, 2, conservative) for conservative in (False, True)]
        for key in permutation:
            for sketch in sketches:
                sketch.update(mapping[key])
        yield ("".join(permutation), *(sketch.query(mapping["C"]) for sketch in sketches))


if __name__ == "__main__":
    print("stream,standard_C,conservative_C")
    for row in traces():
        print(*row, sep=",")
