"""Thermal Step Atlas. Units: kelvin, second, joule, watt."""
import argparse
import csv
import json
import math
import sys
from time import perf_counter_ns

import mpmath as mp
import numpy as np
from scipy.linalg import cho_factor, cho_solve, eigh


def number(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("expected a finite JSON number")
    return float(value)


class PrecisionNetwork:
    """Reassemble small ill-conditioned graph systems from their original edges."""
    def __init__(self, capacities, edges, log_condition):
        if len(capacities) > 32:
            raise ValueError("unresolved precision: multiprecision supports up to 32 nodes per solve")
        self.ctx = mp.mp.clone()
        self.ctx.dps = max(50, int(math.ceil(log_condition)) + 32)
        self.c = [self.ctx.mpf(float(x)) for x in capacities]
        self.lap = self.ctx.matrix(len(self.c))
        for a, b, g in edges:
            g = self.ctx.mpf(g)
            self.lap[a, a] += g
            self.lap[b, b] += g
            self.lap[a, b] -= g
            self.lap[b, a] -= g

    def modes(self):
        scale = self.ctx.diag([1 / self.ctx.sqrt(c) for c in self.c])
        values, vectors = self.ctx.eigsy(scale * self.lap * scale)
        return np.array(list(values), dtype=float), np.array(vectors.tolist(), dtype=float)

    def backward_solver(self, h):
        lower = self.ctx.cholesky(self.ctx.diag(self.c) + self.ctx.mpf(h) * self.lap)
        def solve(t):
            rhs = self.ctx.matrix([c * self.ctx.mpf(float(v)) for c, v in zip(self.c, t)])
            y = self.ctx.matrix(len(self.c), 1)
            for i in range(len(self.c)):
                dot = self.ctx.fsum(lower[i, j] * y[j] for j in range(i))
                y[i] = (rhs[i] - dot) / lower[i, i]
            return np.array(list(self.ctx.U_solve(lower.T, y)), dtype=float)
        return solve


class Network:
    def __init__(self, data):
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        for key in ("capacity", "temperature", "edges"):
            if not isinstance(data.get(key), list):
                raise ValueError(f"{key} must be an array")
        self.c = np.array([number(x) for x in data["capacity"]])
        self.initial = np.array([number(x) for x in data["temperature"]])
        n = len(self.c)
        if not 1 <= n <= 256 or np.any(self.c <= 0):
            raise ValueError("supply 1 to 256 positive capacities")
        if self.initial.shape != (n,) or np.any(self.initial < 0):
            raise ValueError("supply one nonnegative Kelvin temperature per node")
        self.lap = np.zeros((n, n))
        self.edges = []
        neighbours = [set() for _ in range(n)]
        for edge in data["edges"]:
            if not isinstance(edge, list) or len(edge) != 3:
                raise ValueError("each edge requires [node, node, conductance]")
            a, b, g = edge
            if any(type(i) != int or not 0 <= i < n for i in (a, b)) or a == b:
                raise ValueError("edge endpoints must be distinct in-range integer indices")
            g = number(g)
            if g <= 0 or b in neighbours[a]:
                raise ValueError("supply each positive undirected edge exactly once")
            neighbours[a].add(b)
            neighbours[b].add(a)
            self.edges.append((a, b, g))
            self.lap[a, a] += g
            self.lap[b, b] += g
            self.lap[a, b] -= g
            self.lap[b, a] -= g
        self.components = []
        unseen = set(range(n))
        while unseen:
            todo = [unseen.pop()]
            group = list(todo)
            while todo:
                fresh = neighbours[todo.pop()] & unseen
                unseen.difference_update(fresh)
                group.extend(fresh)
                todo.extend(fresh)
            self.components.append(np.array(sorted(group)))
        self.modes = []
        self.max_rate = 0.
        self.precise_components = []
        for ids in self.components:
            root = np.sqrt(self.c[ids])
            matrix = self.lap[np.ix_(ids, ids)] / root[:, None] / root
            rates, basis = eigh(matrix)
            # A backward-stable dense eigensolver can perturb slow rates by
            # O(n eps lambda_max). Rebuild from edges before trusting such a mode.
            if len(ids) > 1 and rates[1] * 1e-10 < len(ids) * np.finfo(float).eps * rates[-1]:
                index = {node: i for i, node in enumerate(ids)}
                edges = [(index[a], index[b], g) for a, b, g in self.edges if a in index]
                gs = [g for _, _, g in edges]
                spread = (math.log10(max(gs)) - math.log10(min(gs))
                          + math.log10(max(self.c[ids])) - math.log10(min(self.c[ids]))
                          + 3 * math.log10(len(ids)))
                rates, basis = PrecisionNetwork(self.c[ids], edges, spread).modes()
                self.precise_components.append(ids.tolist())
            rates[0] = 0.  # Each component has exactly one stationary mode.
            if len(rates) > 1 and rates[1] <= 0:
                raise ValueError("positive eigenmode unresolved in float64")
            self.max_rate = max(self.max_rate, rates[-1])
            avg = np.average(self.initial[ids], weights=self.c[ids])
            coeff = basis[:, 1:].T @ ((self.initial[ids] - avg) * root)
            self.modes.append((ids, avg, root, rates[1:], basis[:, 1:], coeff))
        self.positive_limit = 1 / max(np.diag(self.lap) / self.c) if self.edges else math.inf
        self.spectral_limit = 2 / self.max_rate if self.edges else math.inf

    def exact(self, t):
        if t == 0:
            return self.initial.copy()
        result = np.empty_like(self.initial)
        for ids, avg, root, rates, basis, coeff in self.modes:
            result[ids] = avg + (basis @ (np.exp(-t * rates) * coeff)) / root
        return result

    def backward_solver(self, h):
        # Bound cond(C + hL) by cond(C) (1 + h lambda_max).
        log_cond = math.log10(max(self.c)) - math.log10(min(self.c))
        if self.max_rate:
            log_cond += np.logaddexp(0., math.log(h) + math.log(self.max_rate)) / math.log(10)
        if log_cond > math.log10(1e-10 / (len(self.c) * np.finfo(float).eps)):
            return PrecisionNetwork(self.c, self.edges, log_cond).backward_solver(h), True
        factor = cho_factor(np.diag(self.c) + h * self.lap)
        return lambda temp: cho_solve(factor, self.c * temp), False

    def solve_residual(self, new, old, h):
        # Pairwise differences avoid forming L*T from almost cancelling terms.
        r = self.c.astype(np.longdouble) * (new.astype(np.longdouble) - old)
        for a, b, g in self.edges:
            flux = np.longdouble(h) * g * (np.longdouble(new[a]) - new[b])
            r[a] += flux
            r[b] -= flux
        return float(np.max(np.abs(r)))

    def metrics(self, temp, exact):
        drift = overshoot = 0.
        for ids in self.components:
            initial, now = self.initial[ids], temp[ids]
            drift = max(drift, abs(self.c[ids] @ (now - initial)))
            overshoot = max(overshoot, max(now) - max(initial), min(initial) - min(now))
        delta = temp - exact
        scale = max(abs(delta))
        rms = scale * math.sqrt(np.average((delta / scale) ** 2, weights=self.c)) if scale else 0.
        return rms, drift, overshoot


def step_budget(net, tolerance):
    """Uniform modal gain-error allowance, valid for shorter tail steps too."""
    if not 0 < tolerance < 1:
        raise ValueError("tolerance must be a fraction strictly between zero and one")
    if not net.edges:
        return dict(tolerance=tolerance, forward_step_s=None, backward_step_s=None)
    z_forward = min(1., 4 * tolerance / (1 + math.sqrt(1 + 8*tolerance)))
    return dict(tolerance=tolerance, forward_step_s=z_forward/net.max_rate,
                backward_step_s=2*tolerance/net.max_rate)


def grid(step, stop):
    if min(step, stop) <= 0 or not all(map(math.isfinite, (step, stop))):
        raise ValueError("step and duration must be positive and finite")
    if stop / step > 100000:
        raise ValueError("over 100000 steps per run; increase --step or reduce --duration")
    count = int(stop / step)
    for i in range(1, count + 1):
        yield i * step, step
    tail = stop - count * step
    if count == 0 or tail > 8 * math.ulp(stop):
        yield stop, tail


def simulate(net, step, stop, method, write=None):
    temp = net.initial.copy()
    factors = {}
    cost = dict(factorizations=0, solves=0, edge_evaluations=0, factor_ns=0, advance_ns=0, precise_factorizations=0)
    worst = np.zeros(3)
    max_residual = 0.
    completed = 0
    t = 0.
    latest = (0., 0., 0.)
    if write:
        write(0, t, temp, latest, 0.)
    status = "finite"
    for i, (next_time, h) in enumerate(grid(step, stop), 1):
        try:
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                residual = 0.
                if method == "forward":
                    start = perf_counter_ns()
                    flow = np.zeros_like(temp)
                    for a, b, g in net.edges:
                        q = g * (temp[b] - temp[a])
                        flow[a] += q
                        flow[b] -= q
                    value = temp + h * (flow / net.c)
                    cost["edge_evaluations"] += len(net.edges)
                    cost["advance_ns"] += perf_counter_ns() - start
                else:
                    if h not in factors:
                        start = perf_counter_ns()
                        factors[h], precise = net.backward_solver(h)
                        cost["precise_factorizations"] += int(precise)
                        cost["factorizations"] += 1
                        cost["factor_ns"] += perf_counter_ns() - start
                    start = perf_counter_ns()
                    value = factors[h](temp)
                    cost["advance_ns"] += perf_counter_ns() - start
                    cost["solves"] += 1
                    residual = net.solve_residual(value, temp, h)
                metrics = net.metrics(value, net.exact(next_time))
                if not np.isfinite([*metrics, residual]).all():
                    raise FloatingPointError
        except FloatingPointError:
            status = "numeric_range_exceeded"
            break
        temp, latest, t, completed = value, metrics, next_time, i
        worst = np.maximum(worst, latest)
        max_residual = max(max_residual, residual)
        if write:
            write(i, t, temp, latest, residual)
    return dict(status=status, reached_s=t, steps=completed, peak_wrms_K=worst[0],
                end_wrms_K=latest[0], peak_component_energy_drift_J=worst[1],
                peak_overshoot_K=worst[2], peak_solve_residual_J=max_residual, **cost)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["trace", "scan", "limits", "budget"])
    p.add_argument("network", help="JSON with capacity, temperature, edges")
    p.add_argument("--step", type=float, default=1.)
    p.add_argument("--duration", type=float, help="seconds; scan defaults to 8 local limits")
    p.add_argument("--tolerance", type=float, default=.05, help="fractional modal gain error for budget")
    args = p.parse_args()
    with open(args.network, encoding="utf-8") as src:
        net = Network(json.load(src))
    if args.mode == "budget":
        print(json.dumps(step_budget(net, args.tolerance), indent=2))
        return
    local = net.positive_limit
    if args.mode == "limits":
        print(json.dumps(dict(positive_limit_s=local if net.edges else None,
                              spectral_limit_s=net.spectral_limit if net.edges else None,
                              components=[x.tolist() for x in net.components],
                              multiprecision_mode_components=net.precise_components), indent=2))
        return
    if args.mode == "scan" and not net.edges:
        raise ValueError("scan needs a conducting edge to define nondimensional time")
    stop = args.duration if args.duration is not None else 8 * (local if net.edges else args.step)
    out = csv.writer(sys.stdout, lineterminator="\n")
    if args.mode == "trace":
        out.writerow(["method", "step", "time_s", *[f"T{i}_K" for i in range(len(net.c))],
                      "wrms_K", "component_drift_J", "overshoot_K", "solve_residual_J"])
        for method in ("forward", "backward"):
            result = simulate(net, args.step, stop, method,
                              lambda i, t, v, m, r: out.writerow([method, i, t, *v, *m, r]))
            if result["status"] != "finite":
                raise ValueError(f"{method} exceeded numeric range after {result['reached_s']} s")
    else:
        header = False
        settings = [(f"local_x{x}", local * x) for x in (.25, .9, 1, 1.25, 2, 4)]
        settings += [(f"spectral_x{x}", net.spectral_limit * x) for x in (.99, 1.01)]
        for label, dt in settings:
            for method in ("forward", "backward"):
                result = simulate(net, dt, stop, method)
                if not header:
                    out.writerow(["setting", "method", "dt_s", "requested_duration_s", *result])
                    header = True
                out.writerow([label, method, dt, stop, *result.values()])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, OverflowError, np.linalg.LinAlgError) as exc:
        sys.exit(f"atlas: {exc}")
