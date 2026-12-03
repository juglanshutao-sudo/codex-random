"""Print the rank results of a change in measurement units, in both implementations."""
from statistics import mean

import numpy as np

from experiment import count_tails, design
from v0 import differences, tail


def main():
    clusters, people = design(8), design(16)
    print("case,scale,cluster_matrix,individual_matrix,cluster_direct,individual_direct")
    cases = {"ranks": np.arange(16.), "constant": np.repeat(7., 16),
             "tied_binary": np.repeat([0., 0., 0., 1.], 4)}
    for name, values in cases.items():
        for scale in (1., 1e-16, 1e16):
            y = (values*scale).reshape(1, 8, 2)
            _, c, p = count_tails(y, [0], clusters, people)
            means = [mean(row.tolist()) for row in y[0]]
            observed = next(differences(means))[1]
            print(f"{name},{scale:g},{c[0]},{p[0]},{tail(means, observed)},{tail(y.ravel(), observed)}")


if __name__ == "__main__":
    main()
