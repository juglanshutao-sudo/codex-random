"""Reproduce FDEEP-003CD6C1-P01-R1 observations from the frozen protocol."""

import argparse
import csv
import json
from bisect import bisect_left
from dataclasses import dataclass
from fractions import Fraction
from math import fsum, isfinite
from pathlib import Path

from observation_exact import averages, sensor_index
from solver import SCHEMES, step


PROTOCOL = Path(__file__).resolve().parent / "observation-r1" / "protocol.json"
TOLERANCE = 1e-12
KEY = ("case", "n", "scheme", "policy")
HEADERS = {
    "events": KEY + ("target_tick", "left_tick", "right_tick", "represented_tick", "publish_tick",
                     "age_ticks", "latency_ticks", "updates_needed", "l1",
                     "represented_mass_residual", "target_mass_error"),
    "sensors": KEY + ("target_tick", "sensor_x", "cell_index", "exact", "observed"),
    "runs": KEY + ("steps", "endpoint_l1", "boundary_net_inflow", "mass_residual",
                   "max_step_mass_residual", "max_node_mass_residual", "min_density", "max_density"),
}


def integral(values, dx):
    return dx * fsum(values)


def l1_distance(a, b, dx):
    return dx * fsum(abs(x - y) for x, y in zip(a, b, strict=True))


def check_residual(value, context):
    if not isfinite(value) or abs(value) > TOLERANCE:
        raise ArithmeticError(f"{context} mass residual {value!r} exceeds {TOLERANCE}")


@dataclass(frozen=True)
class Node:
    values: tuple
    inflow: float


@dataclass(frozen=True)
class Trajectory:
    ticks: tuple
    nodes: tuple
    max_step_residual: float
    max_node_residual: float
    low: float
    high: float


def integrate(initial, ticks, ticks_per_unit, left, right, scheme):
    """Archive nodes of one trajectory, checking all nodes including its final one."""
    dx = 2 / len(initial)
    last_mass = initial_mass = integral(initial, dx)
    nodes = [Node(tuple(initial), 0.0)]
    transfers = []
    low, high = min(initial), max(initial)
    max_step_residual = max_node_residual = 0.0
    for start, end in zip(ticks, ticks[1:]):
        dt = (end - start) / ticks_per_unit
        values, flux_in, flux_out = step(nodes[-1].values, left, right, dt / dx, scheme)
        if not all(isfinite(v) for v in values):
            raise ArithmeticError(f"nonfinite {scheme} density at tick {end}")
        transfer = dt * (flux_in - flux_out)
        transfers.append(transfer)
        inflow = fsum(transfers)
        mass = integral(values, dx)
        step_residual = mass - last_mass - transfer
        node_residual = mass - initial_mass - inflow
        check_residual(step_residual, f"{scheme} update {start}–{end}")
        check_residual(node_residual, f"{scheme} trajectory through tick {end}")
        max_step_residual = max(max_step_residual, abs(step_residual))
        max_node_residual = max(max_node_residual, abs(node_residual))
        last_mass = mass
        low, high = min(low, min(values)), max(high, max(values))
        if low < left - TOLERANCE or high > right + TOLERANCE:
            raise ArithmeticError(f"{scheme} left density bounds [{left},{right}] at tick {end}")
        nodes.append(Node(tuple(values), inflow))
    return Trajectory(tuple(ticks), tuple(nodes), max_step_residual, max_node_residual, low, high)


def read_at(trajectory, tick, kind):
    """Return observed state, accumulated inflow and publication metadata."""
    ticks, nodes = trajectory.ticks, trajectory.nodes
    upper = bisect_left(ticks, tick)
    if kind == "split":
        if ticks[upper] != tick:
            raise ValueError("split observation must be a trajectory node")
        node = nodes[upper]
        return node.values, node.inflow, tick, tick, tick, tick, upper
    lower = upper - 1
    a, b = ticks[lower], ticks[upper]
    if not a < tick < b:
        raise ValueError("frozen uniform-grid requests must strictly bracket two nodes")
    if kind == "hold":
        node = nodes[lower]
        return node.values, node.inflow, a, b, a, tick, lower
    if kind != "linear":
        raise ValueError(f"unknown observation kind {kind}")
    w = (tick - a) / (b - a)
    first, second = nodes[lower], nodes[upper]
    values = tuple((1 - w) * x + w * y for x, y in zip(first.values, second.values, strict=True))
    inflow = (1 - w) * first.inflow + w * second.inflow
    return values, inflow, a, b, tick, b, upper


def grids(n, end, scale, events):
    if end * n % scale:
        raise ValueError("macro CFL 0.5 must give a whole number of updates")
    k = end * n // scale  # dx=2/n and dt=dx/2
    sizes = (k, k + len(events))
    if not k or any(end % count for count in sizes):
        raise ValueError("regular grids must have integer ticks per step")
    base, matched = (tuple(range(0, end + 1, end // count)) for count in sizes)
    if set(events).intersection(base) or set(events).intersection(matched):
        raise ValueError("frozen events must be off both uniform grids")
    split = tuple(sorted((*base, *events)))
    return base, split, matched


def record_policy(tables, case, n, scheme, policy, trajectory, reference, sensor_cells, cfg):
    key = (case, n, scheme, policy)
    kind = policy.split("_")[-1]
    dx = 2 / n
    initial_mass = integral(reference[0], dx)
    end = cfg["end_tick"]
    final = trajectory.nodes[-1]
    tables["runs"].append(key + (
        len(trajectory.nodes) - 1, l1_distance(final.values, reference[end], dx), final.inflow,
        integral(final.values, dx) - initial_mass - final.inflow, trajectory.max_step_residual,
        trajectory.max_node_residual, trajectory.low, trajectory.high,
    ))

    for tick in cfg["events"]:
        values, inflow, a, b, represented, published, updates = read_at(trajectory, tick, kind)
        truth = reference[tick]
        observed_mass = integral(values, dx)
        closure = observed_mass - initial_mass - inflow
        check_residual(closure, f"{key} represented at {represented} for target {tick}")
        tables["events"].append(key + (
            tick, a, b, represented, published, tick - represented, published - tick, updates,
            l1_distance(values, truth, dx), closure, observed_mass - integral(truth, dx),
        ))
        for x, index in sensor_cells:
            exact, observed = truth[index], values[index]
            if case == "flat":
                middle = float(Fraction(cfg["cases"][case]["left"]))
                for offset in cfg["threshold_offsets"]:
                    cut = middle + float(Fraction(offset)) - cfg["tie_tolerance"]
                    if (exact >= cut) != (observed >= cut):
                        raise ArithmeticError(f"{key} flat alert mismatch at {tick}, x={x}")
            tables["sensors"].append(key + (tick, x, index, exact, observed))


def collect(cfg):
    tables = {name: [] for name in HEADERS}
    events, end, scale = cfg["events"], cfg["end_tick"], cfg["ticks_per_unit"]
    if sorted(set(events)) != events or not all(0 < tick < end for tick in events):
        raise ValueError("events must be unique, ordered, strictly interior ticks")
    for case, spec in cfg["cases"].items():
        left, right, origin = (Fraction(spec[key]) for key in ("left", "right", "origin"))
        for n in cfg["grids"]:
            base, split, matched = grids(n, end, scale, events)
            reference = {tick: averages(n, left, right, origin, Fraction(tick, scale))
                         for tick in (0, *events, end)}
            sensor_cells = [(str(x), sensor_index(n, x)) for x in map(Fraction, cfg["sensors"])]
            for scheme in SCHEMES:
                for ticks, policies in [(base, ("base_hold", "base_linear")),
                                        (split, ("split",)),
                                        (matched, ("matched_hold", "matched_linear"))]:
                    trajectory = integrate(reference[0], ticks, scale, float(left), float(right), scheme)
                    for policy in policies:
                        record_policy(tables, case, n, scheme, policy, trajectory, reference,
                                      sensor_cells, cfg)
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new directory for three CSV files")
    out = parser.parse_args().out
    if out.exists() or out.is_symlink():
        parser.error(f"output already exists: {out}")
    with PROTOCOL.open(encoding="utf-8") as handle:
        tables = collect(json.load(handle))
    # Reserve exclusively after computing and validating the complete experiment.
    # In particular, simultaneous invocations cannot replace each other's files.
    try:
        out.mkdir()
    except OSError as error:
        parser.error(str(error))
    created = []
    try:
        for name, rows in tables.items():
            path = out / f"{name}.csv"
            with path.open("x", newline="", encoding="utf-8") as handle:
                created.append(path)
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(HEADERS[name])
                writer.writerows(rows)
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        out.rmdir()
        raise
    print(", ".join(f"{len(rows)} {name}" for name, rows in tables.items()))


if __name__ == "__main__":
    main()
