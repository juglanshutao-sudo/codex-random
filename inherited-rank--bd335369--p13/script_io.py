"""The shared input grammar. No scheduling or auditing logic lives here."""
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
