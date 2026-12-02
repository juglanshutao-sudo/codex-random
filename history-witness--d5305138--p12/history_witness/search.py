"""Bounded order search with exact failed-state memoization and safe components."""
from dataclasses import dataclass
from time import monotonic
from .history import same, canonical, HistoryError
from .models import get_model, KeyedRegister, Transition


class Exhausted(Exception):
    pass


@dataclass(frozen=True)
class Limits:
    states: int = 200000
    steps: int = 1000000
    seconds: float = 10.0

    def validate(self):
        import math
        if type(self.states) is not int or type(self.steps) is not int or self.states < 0 or self.steps < 0:
            raise HistoryError("state and transition budgets must be nonnegative integers")
        if type(self.seconds) not in (float, int) or not math.isfinite(self.seconds) or self.seconds < 0:
            raise HistoryError("time budget must be a finite nonnegative number")


class Budget:
    def __init__(self, limits):
        limits.validate()
        self.limits = limits
        self.started = monotonic()
        self.states = self.steps = self.hits = self.memo_peak = 0

    def tick(self):
        if monotonic() - self.started >= self.limits.seconds:
            raise Exhausted("time_budget")

    def state(self):
        self.tick()
        if self.states >= self.limits.states:
            raise Exhausted("state_budget")
        self.states += 1

    def step(self):
        self.tick()
        if self.steps >= self.limits.steps:
            raise Exhausted("transition_budget")
        self.steps += 1

    def stats(self):
        return {"states": self.states, "transitions": self.steps, "cache_hits": self.hits,
                "memo_peak_entries": self.memo_peak, "elapsed_seconds": round(monotonic() - self.started, 6)}


def components(ops, model, mode, budget):
    if mode not in ("auto", "off"):
        raise HistoryError("partition must be auto or off")
    if mode == "off" or type(model) is not KeyedRegister:
        return [tuple(ops)], "disabled" if mode == "off" else "whole_object"
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for op in ops:
        budget.tick()
        footprint = model.footprint(op)
        first = find(footprint[0])
        for key in footprint[1:]:
            parent[find(key)] = find(first)
    groups = {}
    for op in ops:
        root = find(model.footprint(op)[0])
        groups.setdefault(root, []).append(op)
    return [tuple(g) for g in groups.values()] or [()], "disjoint_key_components"


def _search(ops, model, initial, budget, memo):
    history_plugin = model.__class__.__module__ != "history_witness.models"
    n = len(ops)
    required = sum(1 << i for i, op in enumerate(ops) if not op.pending)
    predecessors = []
    for op in ops:
        budget.tick()
        predecessors.append(sum(1 << j for j, other in enumerate(ops)
                                if other.end is not None and other.end < op.call))
    dead = set()
    deepest = []
    rejection_depth, rejections = -1, []
    # Explicit frames avoid recursion limits on sequential histories.
    stack = [{"mask": 0, "state": initial, "via": None}]

    def children(frame):
        nonlocal rejection_depth, rejections
        mask, state = frame["mask"], frame["state"]
        for i, op in enumerate(ops):
            budget.tick()
            bit = 1 << i
            if mask & bit or predecessors[i] & ~mask:
                continue
            budget.step()  # includes rejected and no-effect candidate attempts
            transitions = (Transition(state, None),) if op.status == "fail" else model.transitions(state, op)
            iterator = iter(transitions)
            while True:
                budget.tick()
                try:
                    transition = next(iterator)
                except StopIteration:
                    break
                budget.step()  # also bounds nondeterministic enumeration
                if op.status == "ok" and not same(op.result, transition.result):
                    depth = mask.bit_count()
                    if depth > rejection_depth:
                        rejection_depth, rejections = depth, []
                    if depth == rejection_depth and len(rejections) < 12:
                        rejections.append({"operation": op.id, "recorded": op.result,
                                           "legal_result": transition.result, "state": state})
                    continue
                # Validate exact serializability of plugin state/result now.
                canonical(transition.state)
                canonical(transition.result)
                yield {"mask": mask | bit, "state": transition.state,
                       "via": {"id": op.id, "result": transition.result,
                               "completion": "inferred" if op.pending else op.status,
                               **({"state": transition.state} if history_plugin else {})}}

    while stack:
        frame = stack[-1]
        budget.tick()
        if "children" not in frame:
            if frame["mask"] & required == required:
                return [f["via"] for f in stack[1:]], {"deepest_prefix": deepest}
            key = (frame["mask"], canonical(frame["state"]))
            if memo and key in dead:
                budget.hits += 1
                stack.pop()
                continue
            budget.state()
            frame["key"] = key
            frame["children"] = children(frame)
            if len(stack) - 1 > len(deepest):
                deepest = [f["via"]["id"] for f in stack[1:]]
        try:
            stack.append(next(frame["children"]))
        except StopIteration:
            if memo:
                dead.add(frame["key"])
                budget.memo_peak = max(budget.memo_peak, len(dead))
            stack.pop()
    return None, {"deepest_prefix": deepest, "rejection_depth": rejection_depth,
                  "rejection_samples": rejections, "samples_are_not_a_proof": True,
                  "exhausted_states": len(dead) if memo else None}


def _merge(paths, ops, budget):
    selected = {step["id"]: step for path in paths for step in path}
    original = {op.id: op for op in ops}
    edges = {oid: set() for oid in selected}
    for oid in selected:
        budget.tick()
        op = original[oid]
        edges[oid].update(aid for aid in selected if original[aid].end is not None
                          and original[aid].end < op.call)
    for path in paths:
        for left, right in zip(path, path[1:]):
            edges[right["id"]].add(left["id"])
    result, done = [], set()
    while len(done) < len(selected):
        budget.tick()
        ready = [oid for oid, pred in edges.items() if oid not in done and pred <= done]
        if not ready:
            raise RuntimeError("component merge cycle: model partition invariant failed")
        oid = min(ready, key=lambda i: original[i].call)
        result.append(selected[oid])
        done.add(oid)
    return result


def check(history, limits=None, memo=True, partition="auto"):
    budget = Budget(limits or Limits())
    partition_info = {"strategy": "not_started", "groups": []}
    diagnostics = []
    try:
        budget.tick()
        model = get_model(history.meta["model"])
        initial = model.initial(history.meta["initial"])
        for op in history.operations:
            budget.tick()
            model.validate(op)
        groups, strategy = components(history.operations, model, partition, budget)
        partition_info = {"strategy": strategy, "groups": [[op.id for op in g] for g in groups]}
        paths = []
        for group in groups:
            state = initial
            if len(groups) > 1:
                keys = {key for op in group for key in model.footprint(op)}
                state = {k: v for k, v in initial.items() if k in keys}
            path, diag = _search(group, model, state, budget, memo)
            diagnostics.append(diag)
            if path is None:
                return {"status": "nonlinearizable", "reason": "search_exhausted", "history_sha256": history.digest,
                        "partition": partition_info, "diagnostics": diagnostics, "stats": budget.stats()}
            paths.append(path)
        order = _merge(paths, history.operations, budget) if len(paths) > 1 else paths[0]
        selected = {s["id"] for s in order}
        witness = {"format": "history-witness-certificate/v1", "history": list(history.records),
                   "history_sha256": history.digest, "model": history.meta["model"], "order": order,
                   "dropped": [op.id for op in history.operations if op.id not in selected]}
        # Replay is independent of the search traversal and built-in transition code.
        from .replay import replay
        verified = replay(witness, check_final=False)
        witness["final_state"] = verified["final_state"]
        budget.tick()
        return {"status": "linearizable", "reason": "witness_found", "history_sha256": history.digest,
                "partition": partition_info, "witness": witness, "stats": budget.stats()}
    except Exhausted as exc:
        return {"status": "unknown", "reason": str(exc), "history_sha256": history.digest,
                "partition": partition_info, "stats": budget.stats()}
