"""Validated single-mode project with internal topological indices."""
import math
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter


def integer(value, low, field):
    if type(value) is not int or value < low:
        raise ValueError(f"{field}: expected integer >= {low}")
    return value


def name(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: expected nonempty string")
    return value


@dataclass
class Project:
    resources: list
    cap: list
    ids: list
    dur: list
    demand: list
    pred: list
    tail: list
    followers: list
    bound: int
    horizon: int

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict):
            raise ValueError("project must be an object")
        caps = data.get("capacity")
        if not isinstance(caps, dict) or not caps:
            raise ValueError("capacity must be a nonempty resource map")
        resources = [name(r, "resource") for r in caps]
        cap = [integer(caps[r], 1, "capacity") for r in resources]
        rows = data.get("tasks")
        if not isinstance(rows, list) or not rows:
            raise ValueError("tasks must be a nonempty list")
        tasks = {}
        for task in rows:
            if not isinstance(task, dict):
                raise ValueError("task must be an object")
            key = name(task.get("id"), "task id")
            if key in tasks:
                raise ValueError(f"duplicate task {key}")
            duration = integer(task.get("duration"), 1, f"{key} duration")
            req = task.get("demand")
            if not isinstance(req, dict) or set(req) != set(resources):
                raise ValueError(f"{key}: demand must specify every resource")
            vector = [integer(req[r], 0, f"{key}/{r} demand") for r in resources]
            if any(a > b for a, b in zip(vector, cap)):
                raise ValueError(f"{key}: demand exceeds capacity")
            prev = task.get("after", [])
            if not isinstance(prev, list) or any(not isinstance(p, str) for p in prev):
                raise ValueError(f"{key}: after must be a list of task IDs")
            if len(set(prev)) != len(prev):
                raise ValueError(f"{key}: duplicate predecessor")
            tasks[key] = duration, vector, prev
        deps = {k: tasks[k][2] for k in sorted(tasks)}
        if any(p not in tasks for prev in deps.values() for p in prev):
            raise ValueError("unknown predecessor")
        try:
            ids = list(TopologicalSorter(deps).static_order())
        except CycleError as exc:
            raise ValueError("precedence cycle") from exc
        idx = {k: i for i, k in enumerate(ids)}
        dur = [tasks[k][0] for k in ids]
        demand = [tasks[k][1] for k in ids]
        pred = [[idx[p] for p in deps[k]] for k in ids]
        tail = dur.copy()
        descendants = [set() for _ in ids]
        for i in reversed(range(len(ids))):
            for p in pred[i]:
                tail[p] = max(tail[p], dur[p] + tail[i])
                descendants[p].add(i)
                descendants[p].update(descendants[i])
        work = [sum(dur[i] * demand[i][r] for i in range(len(ids)))
                for r in range(len(cap))]
        bound = max(max(tail), max((a + b - 1) // b for a, b in zip(work, cap)))
        return cls(resources, cap, ids, dur, demand, pred, tail,
                   [len(s) for s in descendants], bound, sum(dur))


def threshold_value(x):
    if not math.isfinite(x) or x < 0:
        raise ValueError("threshold must be finite and nonnegative")
    return x
