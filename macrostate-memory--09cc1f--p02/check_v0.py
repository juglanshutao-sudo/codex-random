"""V0: independent direct sums over microstate paths and two analytic controls."""
import itertools
import json
import numpy as np
from model import generated, stationary, stationary_diagnostics, theory, triples


def main():
    out = []
    for m, d, b in [(0.05, 0, .5), (.05, .9, .5), (.4, .45, .2)]:
        p, g = generated(m, d, b)
        for label, rho in [("stationary", stationary(p)), ("point", np.array([1., 0, 0, 0]))]:
            direct = np.zeros((2, 2, 2))
            for i, j, k in itertools.product(range(4), repeat=3):
                direct[g[i], g[j], g[k]] += rho[i]*p[i, j]*p[j, k]
            err = np.abs(triples(p, g, rho)-direct).max()
            cmi = theory(direct)["cmi"]
            assert err < 1e-12 and abs(direct.sum()-1) < 1e-12
            if d == 0:
                assert abs(cmi) < 1e-12 and stationary_diagnostics(p, g)["exit_spread"] < 1e-12
            if d == .9 and label == "stationary":
                assert cmi > 1e-5
            out.append(dict(mix=m, contrast=d, balance=b, initial=label, max_error=err, cmi=cmi))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
