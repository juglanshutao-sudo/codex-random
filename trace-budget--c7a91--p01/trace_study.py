"""Fixed-budget implicit trace estimators and independent numerical controls."""
from dataclasses import dataclass
from time import perf_counter_ns
import numpy as np


def rng(seed, trial, stream):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, trial, stream])))


def positive_qr(matrix):
    q, r = np.linalg.qr(matrix, mode="reduced")
    return q * np.where(r.diagonal() < 0, -1.0, 1.0)


def inputs(dimension, rank, budget, seed, trial, orientation):
    width = budget // 3
    if orientation == "diagonal":
        basis = np.eye(dimension, rank)
    else:
        basis = positive_qr(rng(seed, trial, 0).normal(size=(dimension, rank)))
    batches = [rng(seed, trial, i).integers(0, 2, (dimension, width), dtype=np.int8)
               .astype(float) * 2 - 1 for i in (1, 2, 3)]
    return basis, np.concatenate(batches, axis=1), batches[0], batches[1]


@dataclass
class CountedOperator:
    multiply: object
    queries: int = 0

    def __call__(self, vectors):
        self.queries += vectors.shape[1]
        return self.multiply(vectors)


def spike_operator(basis, spike):
    return lambda x: x + spike * (basis @ (basis.T @ x))


def analytic_hutch_rrmse(dimension, rank, budget, spike, orientation):
    """Marginal Rademacher RRMSE for a Haar subspace or coordinate spike."""
    if orientation == "diagonal":
        return 0.0
    variance_factor = 2 * rank * (dimension - rank) / ((dimension + 2) * budget)
    return spike * np.sqrt(variance_factor) / (dimension + rank * spike)


def hutchinson(op, probes):
    return float(np.einsum("ij,ij->", probes, op(probes)) / probes.shape[1])


def hutchpp(op, sketch, residual_probes):
    y = op(sketch)
    start = perf_counter_ns()
    q = positive_qr(y)
    qr_ns = perf_counter_ns() - start
    projected_trace = np.einsum("ij,ij->", q, op(q))
    residual = residual_probes - q @ (q.T @ residual_probes)
    return float(projected_trace + hutchinson(op, residual)), qr_ns


def trial_row(trial, basis, probes, sketch, residual, spike, budget):
    truth = basis.shape[0] + basis.shape[1] * spike
    mul = spike_operator(basis, spike)
    h, hp = CountedOperator(mul), CountedOperator(mul)
    def run_h():
        start = perf_counter_ns()
        result = hutchinson(h, probes)
        return result, perf_counter_ns() - start
    def run_hp():
        start = perf_counter_ns()
        result, qr_ns = hutchpp(hp, sketch, residual)
        return result, perf_counter_ns() - start, qr_ns
    # Counterbalance call order so persistent cache warmup is not confounded with method.
    if trial % 2:
        hv, h_ns = run_h()
        pv, hp_ns, qr_ns = run_hp()
    else:
        pv, hp_ns, qr_ns = run_hp()
        hv, h_ns = run_h()
    if h.queries != budget or hp.queries != budget:
        raise RuntimeError("query accounting disagrees with requested budget")
    return dict(trial=trial, spike=spike, truth=truth, hutch=hv, hutchpp=pv,
                hutch_abs=abs(hv - truth), hutchpp_abs=abs(pv - truth),
                hutch_rel=(hv - truth) / truth, hutchpp_rel=(pv - truth) / truth,
                hutch_queries=h.queries, hutchpp_queries=hp.queries,
                hutch_ns=h_ns, hutchpp_ns=hp_ns, qr_ns=qr_ns)


def controls():
    # Independent small dense matrix, explicit projector and per-column quadratic forms.
    d, rank, budget, spike = 27, 3, 12, 7.5
    u, probes, sketch, g = inputs(d, rank, budget, 7101, 0, "random")
    dense = np.eye(d) + spike * u @ u.T
    oracle = CountedOperator(spike_operator(u, spike))
    q, _ = np.linalg.qr(dense @ sketch)
    project = np.eye(d) - q @ q.T
    ref_h = np.mean([z @ dense @ z for z in probes.T])
    ref_pp = np.trace(q.T @ dense @ q) + np.mean([z @ project @ dense @ project @ z for z in g.T])
    got_h = hutchinson(oracle, probes)
    got_pp, _ = hutchpp(oracle, sketch, g)
    row_checks = {}
    for label, s in (("identity", 0), ("diagonal_spike", 256)):
        b, z, sketch, g = inputs(d, rank, budget, 7101, 1, "diagonal")
        row_checks[label] = trial_row(1, b, z, sketch, g, s, budget)
    report = dict(seed=7101, dense_trace=float(np.trace(dense)), analytic_trace=d + rank * spike,
                  dense_h=float(ref_h), implicit_h=got_h, dense_pp=float(ref_pp),
                  implicit_pp=got_pp, both_queries=oracle.queries, controls=row_checks)
    if max(abs(ref_h-got_h), abs(ref_pp-got_pp), abs(np.trace(dense) - (d+rank*spike))) > 1e-10:
        raise ArithmeticError("dense reference disagreement")
    if oracle.queries != 2 * budget or any(row["hutch_abs"] for row in row_checks.values()):
        raise ArithmeticError("query count or diagonal Rademacher invariance failed")
    return report


if __name__ == "__main__":
    import json
    print(json.dumps(controls(), indent=2))
