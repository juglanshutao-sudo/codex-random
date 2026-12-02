"""Single processor, preemptive scheduling. Integers in user-selected time units."""
from collections import Counter
from heapq import heappop, heappush
import json
from pathlib import Path

FORMAT = "deadline-glass/1"
MAX_JOBS = 20000


def load_json(path):
    def no_duplicates(pairs):
        out = {}
        for name, value in pairs:
            if name in out:
                raise ValueError(f"duplicate JSON field {name!r}")
            out[name] = value
        return out
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)


def fields(obj, required, optional, label):
    if not isinstance(obj, dict):
        raise ValueError(f"{label} must be an object")
    missing = required - obj.keys()
    extra = obj.keys() - required - optional
    if missing or extra:
        raise ValueError(f"{label}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def natural(value, low, field):
    if type(value) is not int or value < low:
        raise ValueError(f"{field} must be an integer >= {low}")
    return value


def validate(spec):
    fields(spec, {"horizon", "tasks"}, set(), "scenario")
    horizon = natural(spec["horizon"], 1, "horizon")
    if not isinstance(spec["tasks"], list) or not spec["tasks"]:
        raise ValueError("tasks must be a nonempty array")
    seen = set()
    total = 0
    for task in spec["tasks"]:
        fields(task, {"id", "execution", "deadline", "period", "priority"}, {"offset"}, "task")
        name = task["id"]
        if not isinstance(name, str) or not name or len(name) > 48 or not all(
                ch.isalnum() or ch in "_-" for ch in name):
            raise ValueError("id must contain 1..48 letters, digits, hyphens or underscores")
        if name in seen:
            raise ValueError(f"duplicate task id {name}")
        seen.add(name)
        for key in ("execution", "deadline", "period"):
            natural(task[key], 1, f"{name}.{key}")
        natural(task["priority"], 0, f"{name}.priority")
        offset = natural(task.get("offset", 0), 0, f"{name}.offset")
        if offset < horizon:
            total += 1 + (horizon - 1 - offset) // task["period"]
    if total > MAX_JOBS:
        raise ValueError(f"{total} releases exceed the {MAX_JOBS} job limit; shorten the horizon")


def rank(job, policy):
    return (job["deadline"] if policy == "edf" else job["priority"], job["release"], job["task"])


def simulate(spec, policy):
    validate(spec)
    if policy not in ("edf", "fp"):
        raise ValueError("policy must be edf or fp")
    horizon = spec["horizon"]
    releases, deadlines, ready = [], [], []
    jobmap, segments, events = {}, [], []
    for task in spec["tasks"]:
        t = task.get("offset", 0)
        if t < horizon:
            heappush(releases, (t, task["id"], 1, task))
    now, boundaries = 0, 0
    last = None
    while True:
        boundaries += 1
        # Service in [previous, now) is already charged. A completion at d meets d.
        if last is not None and jobmap[last]["remaining"] == 0:
            heappop(ready)
            j = jobmap[last]
            j["finish"], j["response"] = now, now - j["release"]
            events.append(dict(t=now, kind="complete", job=last, response=j["response"]))
        while deadlines and deadlines[0][0] == now:
            _, name = heappop(deadlines)
            j = jobmap[name]
            if j["remaining"]:
                j["miss_remaining"] = j["remaining"]
                events.append(dict(t=now, kind="miss", job=name, remaining=j["remaining"]))
            else:
                events.append(dict(t=now, kind="deadline_met", job=name))
        # Check deadlines and completions at H, admit releases only for r < H.
        if now == horizon:
            break
        while releases and releases[0][0] == now:
            _, task_id, seq, task = heappop(releases)
            name = f"{task_id}#{seq}"
            due = now + task["deadline"]
            j = dict(id=name, task=task_id, release=now, deadline=due,
                     priority=task["priority"], budget=task["execution"], remaining=task["execution"],
                     finish=None, response=None, miss_remaining=None)
            jobmap[name] = j
            heappush(ready, (rank(j, policy), name))
            if due <= horizon:
                heappush(deadlines, (due, name))
            events.append(dict(t=now, kind="release", job=name, deadline=due))
            following = now + task["period"]
            if following < horizon:
                heappush(releases, (following, task_id, seq+1, task))
        current = ready[0][1] if ready else None
        if now == 0 or current != last:
            if last is not None and jobmap[last]["remaining"]:
                events.append(dict(t=now, kind="preempt", job=last, by=current,
                                   remaining=jobmap[last]["remaining"]))
            events.append(dict(t=now, kind="dispatch" if current else "idle", job=current))
        end = horizon
        if releases:
            end = min(end, releases[0][0])
        if deadlines:
            end = min(end, deadlines[0][0])
        if current is not None:
            end = min(end, now + jobmap[current]["remaining"])
            jobmap[current]["remaining"] -= end - now
        if segments and segments[-1]["job"] == current:
            segments[-1]["end"] = end
        else:
            segments.append(dict(start=now, end=end, job=current))
        now, last = end, current
    misses = [e for e in events if e["kind"] == "miss"]
    first = [e for e in misses if e["t"] == misses[0]["t"]] if misses else []
    return dict(format=FORMAT, policy=policy, scenario=spec, segments=segments,
                events=events, jobs=list(jobmap.values()), first_misses=first, boundaries=boundaries)


def snapshot(trace, t):
    horizon = trace["scenario"]["horizon"]
    if not 0 <= t <= horizon:
        raise ValueError(f"time must be in [0, {horizon}]")
    service = Counter()
    current = None
    for seg in trace["segments"]:
        lo, hi, name = seg["start"], seg["end"], seg["job"]
        if lo > t:
            break
        if name is not None:
            service[name] += min(t, hi) - lo
        if lo <= t < hi:
            current = name
    ready = []
    for job in trace["jobs"]:
        if job["release"] <= t and (job["finish"] is None or job["finish"] > t):
            ready.append(dict(job=job["id"], remaining=job["budget"] - service[job["id"]],
                              rank=rank(job, trace["policy"]), late=job["deadline"] <= t))
    ready.sort(key=lambda row: row["rank"])
    return current, ready


def account(trace, job):
    """CPU occupants while this job is pending, through its deadline or the cut."""
    stop = min(job["deadline"], trace["scenario"]["horizon"])
    if job["finish"] is not None:
        stop = min(stop, job["finish"])
    service = Counter()
    for seg in trace["segments"]:
        width = min(stop, seg["end"]) - max(job["release"], seg["start"])
        if width > 0:
            service[seg["job"]] += width
    return stop, service


def first_difference(left, right):
    a, b = iter(left["segments"]), iter(right["segments"])
    x, y = next(a), next(b)
    t, horizon = 0, left["scenario"]["horizon"]
    while t < horizon:
        if x["job"] != y["job"]:
            return t, x["job"], y["job"]
        t = min(x["end"], y["end"])
        if t < horizon and t == x["end"]:
            x = next(a)
        if t < horizon and t == y["end"]:
            y = next(b)
    return None
