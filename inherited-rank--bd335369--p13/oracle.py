"""Read-only event auditor. Uses reverse reachability; does not import the simulator."""
import argparse
import json
import sys
from script_io import read_json, validate


def require(condition, message):
    if not condition:
        raise ValueError(message)


def equal(actual, expected, label):
    # Serialized comparisons distinguish JSON booleans from the integers 0 and 1.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
            f"{label}: found {actual!r}, expected {expected!r}")


def audit(script, trace, mode):
    jobs = {j["id"]: j for j in script["jobs"]}
    base = {j: jobs[j]["priority"] for j in jobs}
    # Expand CPU instructions to unit tokens. The scheduler keeps residual durations.
    tokens = {j: [(op, arg) for op, arg in job["script"]
                  for _ in range(arg if op == "cpu" else 1)] for j, job in jobs.items()}
    cursor = dict.fromkeys(jobs, 0)
    available, done, owned, waiting = set(), {}, {}, {}
    blocks, pending_finish = [], []
    clock = 0
    stopped = None
    cycle = None
    equal(trace["mode"], mode, "policy")
    equal(trace["base"], base, "base priorities")

    def ready():
        return available.difference(done, waiting)

    def reachable_ranks():
        result = {}
        for target in jobs:
            followers = {target}
            stack = [target]
            while mode == "on" and stack:
                current = stack.pop()
                for donor, mutex in waiting.items():
                    if owned[mutex] == current and donor not in followers:
                        followers.add(donor)
                        stack.append(donor)
            result[target] = max(base[j] for j in followers)
        return result

    def selector(candidates):
        return sorted(candidates, key=lambda j: (-reachable_ranks()[j], j))[0]

    def walk(source):
        edges = []
        seen = set()
        current = source
        while current in waiting and current not in seen:
            seen.add(current)
            mutex = waiting[current]
            edges.append([current, mutex, owned[mutex]])
            current = owned[mutex]
        return edges

    def advance(j):
        cursor[j] += 1
        if cursor[j] == len(tokens[j]):
            pending_finish.append(j)

    for index, f in enumerate(trace["frames"]):
        try:
            require(stopped is None, "events after terminal state")
            equal(f["t"], clock, "clock")
            event = f["event"]
            due = sorted(j for j in jobs if j not in available and jobs[j]["arrival"] == clock)
            next_clock = clock
            if pending_finish:
                j = pending_finish.pop(0)
                equal(f["job"], j, "completed job")
                held = sorted(m for m in owned if owned[m] == j)
                if held:
                    equal((event, f["reason"], f["locks"]), ("error", "exit-holding", held), "exit")
                    stopped = "error"
                else:
                    equal(event, "finish", "immediate completion")
                    done[j] = clock
            elif due:
                equal((event, f["jobs"]), ("arrive", due), "releases")
                available.update(due)
            elif not ready():
                future = [jobs[j]["arrival"] for j in jobs if j not in available]
                require(future, "spurious event after completion")
                equal((event, f["end"]), ("idle", min(future)), "idle interval")
                next_clock = min(future)
            else:
                j = selector(ready())
                equal(f["job"], j, "dispatch")
                op, arg = tokens[j][cursor[j]]
                if op == "cpu":
                    equal((event, f["end"]), ("cpu", clock + 1), "CPU")
                    next_clock += 1
                    advance(j)
                elif op == "lock" and arg not in owned:
                    equal((event, f["lock"]), ("lock", arg), "acquisition")
                    owned[arg] = j
                    advance(j)
                elif op == "lock" and owned[arg] != j:
                    equal((event, f["lock"]), ("block", arg), "blocked acquisition")
                    waiting[j] = arg
                    path = walk(j)
                    equal(f["path"], path, "dependency path")
                    blocks.append(dict(job=j, lock=arg, start=clock, end=None))
                    if path[-1][2] == j:
                        stopped = "cycle"
                        cycle = path
                elif op == "unlock" and owned.get(arg) == j:
                    queued = [w for w in waiting if waiting[w] == arg]
                    recipient = selector(queued) if queued else None
                    equal((event, f["lock"], f["handoff"]), ("unlock", arg, recipient), "handoff")
                    del owned[arg]
                    if recipient:
                        owned[arg] = recipient
                        del waiting[recipient]
                        interval = next(b for b in blocks if b["job"] == recipient and b["end"] is None)
                        interval["end"] = clock
                        advance(recipient)
                    advance(j)
                elif op in ("lock", "unlock"):
                    reason = "recursive-lock" if op == "lock" else "unlock-unowned"
                    equal((event, f["reason"], f["lock"]), ("error", reason, arg), "invalid instruction")
                    stopped = "error"
                else:
                    raise ValueError(f"unknown instruction {op!r}")
            equal(f["effective"], reachable_ranks(), "reachable base-priority maximum")
            equal(f["owner"], owned, "mutex ownership")
            equal(f["wait"], waiting, "wait edges")
            equal(f["ready"], sorted(ready()), "ready tasks")
            if mode == "on" and event in ("block", "unlock"):
                equal(f["chains"], {w: walk(w) for w in waiting}, "donation paths")
            clock = next_clock
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ValueError(f"PI {mode} frame {index} at {clock}: {exc}") from exc
    if not stopped:
        require(len(done) == len(jobs) and not pending_finish, "truncated trace")
        stopped = "complete"
    equal(trace["status"], stopped, "terminal status")
    equal(trace["time"], clock, "terminal clock")
    equal(trace["finished"], done, "finish times")
    equal(trace["blocks"], blocks, "blocking intervals")
    equal(trace.get("cycle"), cycle, "cycle witness")
    return len(trace["frames"])


def check(record):
    validate(record["script"])
    equal(record["format"], "inherited-rank-1", "format")
    return {m: audit(record["script"], record[m], m) for m in ("off", "on")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="+")
    args = parser.parse_args()
    try:
        for path in args.records:
            print(path, check(read_json(path)), "frames OK")
    except (KeyError, TypeError, ValueError, OSError) as exc:
        sys.exit(str(exc))
