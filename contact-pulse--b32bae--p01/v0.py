"""Closed-form plateau counterexample and sensitivity rank."""
import json
import numpy as np


def plateau(c, x, r, b, q):
    left, right = c["thickness_m"]
    k1, k2 = c["conductivity_W_mK"]
    x = np.asarray(x)
    return q * (b + np.where(x < left, r + (left-x)/k1 + right/k2,
                             (left+right-x)/k2))


def verify(c):
    q = c["flux_W_m2"]
    r, b = c["R_m2K_W"], c["B_m2K_W"]
    exchange = b / 2
    result = {}
    for side in ("same", "cross"):
        x = np.array(c[side+"_probes_m"])
        sensitivity = q*np.column_stack((x < c["thickness_m"][0], np.ones(len(x))))
        first = plateau(c, x, r, b, q)
        second = plateau(c, x, r+exchange, b-exchange, q)
        result[side] = dict(rank=int(np.linalg.matrix_rank(sensitivity)), sensitivity=sensitivity.tolist(),
                            parameter_pairs=[[r,b],[r+exchange,b-exchange]],
                            first_K=first.tolist(), second_K=second.tolist())
    assert result["same"]["rank"] == 1 and result["cross"]["rank"] == 2
    return result


if __name__ == "__main__":
    from pathlib import Path
    c = json.loads(Path("example.json").read_text())
    print(json.dumps(verify(c), indent=2))
