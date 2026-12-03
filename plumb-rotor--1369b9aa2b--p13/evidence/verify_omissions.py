"""Independent direct SVD oracle and timed comparison. Run from any working directory."""
import argparse
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rotor


def direct_svd(r, m, w):
    w = w / w.max()
    b = (m.T * (w / w.sum())) @ r
    u, singular, vt = np.linalg.svd(b)
    sign = 1 if np.linalg.det(u @ vt) >= 0 else -1
    matrix = (u * [1, 1, sign]) @ vt
    # Davenport eigenvalue gap expressed only through the signed singular values.
    gap = 2 * (singular[1] + sign * singular[2])
    tol = 64 * np.finfo(float).eps
    status = "numerically_tied" if gap <= tol else "weakly_constrained" if gap < 1e-6 else "resolved"
    return matrix, gap, status


def degrees_between(matrix_a, matrix_b):
    d = matrix_a @ matrix_b.T
    skew = [d[2,1]-d[1,2], d[0,2]-d[2,0], d[1,0]-d[0,1]]
    return math.degrees(math.atan2(np.linalg.norm(skew), np.trace(d) - 1))


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def synthetic(n, rng):
    r = unit(rng.normal(size=(n,3)))
    m = unit(r @ np.array([[0,1,0], [-1,0,0], [0,0,1]]) + .03 * rng.normal(size=(n,3)))
    return r, m, np.exp(rng.uniform(-2,2,n))


def fast(r, m, w):
    report, fractions, *_ = rotor.fit(r,m,w)
    return rotor.omission_results(list(range(len(w))), r,m,w, fractions, report)


def repeated(r, m, w):
    # V1/V2 method: actually recompute all observations and all residuals per omission.
    for i in range(len(w)):
        keep = np.arange(len(w)) != i
        rotor.fit(r[keep], m[keep], w[keep])


def check_case(label, r,m,w):
    full, _, full_status = direct_svd(r,m,w)
    changes = fast(r,m,w)
    max_gap = max_shift = max_prediction = 0.
    statuses = {}
    for i, item in enumerate(changes):
        keep = np.arange(len(w)) != i
        rot, gap, status = direct_svd(r[keep], m[keep], w[keep])
        assert item["removed"] == i and item["status"] == status, (label, item, gap, status)
        statuses[status] = statuses.get(status, 0) + 1
        max_gap = max(max_gap, abs(item["gap"] - gap))
        if status == "numerically_tied":
            assert item["held_out_angle_deg"] is None
        else:
            target = rot @ r[i]
            err = math.degrees(math.atan2(np.linalg.norm(np.cross(target,m[i])), target @ m[i]))
            max_prediction = max(max_prediction, abs(err - item["held_out_angle_deg"]))
        if "numerically_tied" in [status, full_status]:
            assert item["rotation_shift_deg"] is None
        else:
            max_shift = max(max_shift, abs(degrees_between(rot,full) - item["rotation_shift_deg"]))
    assert max_gap < 1e-12 and max_shift < 1e-4 and max_prediction < 1e-4
    return {"case":label,"omissions":len(w),"statuses":statuses,"max_gap_delta":max_gap,
            "max_shift_delta_deg":max_shift,"max_heldout_delta_deg":max_prediction}


def timings(fn, sample):
    values = []
    for _ in range(3):
        start = time.perf_counter()
        fn(*sample)
        values.append(time.perf_counter()-start)
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    rng = np.random.default_rng(136913)
    axis = np.tile([1., 0, 0], (6,1))
    close = unit(np.array([[1.,0,0],[1,1e-4,0],[1,0,1e-4],[1,-1e-4,0]]))
    dominant = np.array([[1.,0,0],[1.,0,0],[0,1,0]])
    rotated = np.array([[0.,1,0],[1.,0,0],[0,1,0]])
    mixed = np.array([[1.,0,0],[0,1,0],[1.,0,0],[0,0,1.]])
    samples = [("one-axis",axis,axis.copy(),np.ones(6)),
               ("weak",close,close[:,[2,0,1]],np.ones(4)),
               ("dominant-295-decades",dominant,rotated,np.array([1e290,1e-5,1e-5])),
               ("mirror", np.eye(3), np.diag([1.,1,-1]), np.ones(3)),
               ("four-with-collinear-pair",mixed,mixed.copy(),np.array([1.,2.,3.,4.])),
               ("noisy-257-block-boundary",*synthetic(257,rng))]
    samples.extend((f"seeded-{n}",*synthetic(n,rng)) for n in range(3,24))
    output = {"seed":136913,"python":platform.python_version(),"numpy":np.__version__,
              "cases":[check_case(*sample) for sample in samples]}
    if args.bench:
        output["timing_seconds"] = []
        for n in [64,256,1024,2048]:
            sample = synthetic(n,rng)
            new = timings(fast,sample)
            old = timings(repeated,sample)
            output["timing_seconds"].append({"n":n,"batched":new,"refit":old,
                                              "median_speedup":statistics.median(old)/statistics.median(new)})
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
