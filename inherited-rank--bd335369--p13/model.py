"""Deterministic, integer-time uniprocessor mutex simulator."""
import json
import re


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key}")
            obj[key] = value
        return obj
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique)


def validate(data):
    def name(value):
        return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,23}", value)

    def integer(value):
        return type(value) is int

    if not isinstance(data, dict) or set(data) != {"title", "jobs"}:
        raise ValueError("expected title and jobs")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("expected a nonempty title")
    jobs = data["jobs"]
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 16:
        raise ValueError("expected 1..16 jobs")
    ids = set()
    work = count = last_arrival = 0
    for job in jobs:
        if not isinstance(job, dict) or set(job) != {"id", "priority", "arrival", "script"}:
            raise ValueError("job must contain id, priority, arrival and script")
        key, arrival, prio, script = (job[k] for k in ("id", "arrival", "priority", "script"))
        if not name(key) or key in ids:
            raise ValueError(f"bad or duplicate job ID {key!r}")
        ids.add(key)
        if not integer(prio) or not integer(arrival) or arrival < 0:
            raise ValueError(f"{key}: expected integer priority and nonnegative integer arrival")
        if not isinstance(script, list) or not script:
            raise ValueError(f"{key}: expected a nonempty script")
        last_arrival = max(arrival, last_arrival)
        count += len(script)
        for op in script:
            if not isinstance(op, list) or len(op) != 2:
                raise ValueError(f"{key}: expected [instruction, operand]")
            kind, arg = op
            if kind == "cpu" and integer(arg) and arg > 0:
                work += arg
            elif kind not in ("lock", "unlock") or not name(arg):
                raise ValueError(f"{key}: invalid instruction {op!r}")
    if count > 256 or last_arrival + work > 512:
        raise ValueError("classroom limit: 256 instructions and latest arrival + CPU demand <= 512")


def priorities(base, wait, owner, inherit):
    ranks = dict(base)
    if inherit:
        changed = True
        while changed:
            changed = False
            for waiter, lock in wait.items():
                holder = owner[lock]
                if ranks[holder] < ranks[waiter]:
                    ranks[holder] = ranks[waiter]
                    changed = True
    return ranks


def path_from(start, wait, owner):
    """Edges from the named task until the first free endpoint or repetition."""
    edges = []
    here = start
    seen = set()
    while here in wait and here not in seen:
        seen.add(here)
        lock = wait[here]
        target = owner[lock]
        edges.append([here, lock, target])
        here = target
    return edges


def run(data, inherit):
    validate(data)
    jobs = {j["id"]: j for j in data["jobs"]}
    base = {j: spec["priority"] for j, spec in jobs.items()}
    pc = dict.fromkeys(jobs, 0)
    remaining = {}
    owner, wait, finished = {}, {}, {}
    entered = set()
    frames, blocks = [], []
    open_blocks = {}
    t = 0

    def rank():
        return priorities(base, wait, owner, inherit)

    def choose(candidates):
        current = rank()
        return min(candidates, key=lambda j: (-current[j], j))

    def record(event, **details):
        if event in ("block", "unlock") and inherit:
            details["chains"] = {w: path_from(w, wait, owner) for w in sorted(wait)}
        frames.append(dict(t=t, event=event, **details, owner=owner.copy(),
                           wait=wait.copy(), effective=rank(),
                           ready=sorted(entered - finished.keys() - wait.keys())))

    def result(status, **details):
        return dict(mode="on" if inherit else "off", status=status, time=t,
                    base=base, finished=finished, blocks=blocks, frames=frames, **details)

    def finish(j):
        if pc[j] != len(jobs[j]["script"]):
            return
        held = sorted(lock for lock, holder in owner.items() if holder == j)
        if held:
            record("error", job=j, reason="exit-holding", locks=held)
            return result("error")
        finished[j] = t
        record("finish", job=j)

    while len(finished) < len(jobs):
        arrivals = sorted(j for j in jobs if j not in entered and jobs[j]["arrival"] == t)
        if arrivals:
            entered.update(arrivals)
            record("arrive", jobs=arrivals)
        ready = entered - finished.keys() - wait.keys()
        if not ready:
            future = [spec["arrival"] for j, spec in jobs.items() if j not in entered]
            end = min(future)
            record("idle", end=end)
            t = end
            continue
        j = choose(ready)
        kind, arg = jobs[j]["script"][pc[j]]
        if kind == "cpu":
            record("cpu", job=j, end=t + 1)
            left = remaining.get(j, arg) - 1
            t += 1
            if left:
                remaining[j] = left
                continue
            remaining.pop(j, None)
            pc[j] += 1
        elif kind == "lock":
            if owner.get(arg) == j:
                record("error", job=j, reason="recursive-lock", lock=arg)
                return result("error")
            if arg in owner:
                wait[j] = arg
                interval = dict(job=j, lock=arg, start=t, end=None)
                blocks.append(interval)
                open_blocks[j] = interval
                path = path_from(j, wait, owner)
                record("block", job=j, lock=arg, path=path)
                if path[-1][2] == j:
                    return result("cycle", cycle=path)
                continue
            owner[arg] = j
            pc[j] += 1
            record("lock", job=j, lock=arg)
        else:
            if owner.get(arg) != j:
                record("error", job=j, reason="unlock-unowned", lock=arg)
                return result("error")
            queued = [w for w in wait if wait[w] == arg]
            recipient = choose(queued) if queued else None
            if recipient:
                del wait[recipient]
                owner[arg] = recipient
                pc[recipient] += 1
                open_blocks.pop(recipient)["end"] = t
            else:
                del owner[arg]
            pc[j] += 1
            record("unlock", job=j, lock=arg, handoff=recipient)
            if recipient:
                failure = finish(recipient)
                if failure:
                    return failure
        failure = finish(j)
        if failure:
            return failure
    return result("complete")
