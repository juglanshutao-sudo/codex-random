#!/usr/bin/env python3
"""Minimum-semester scheduling under a repeating calendar. Python 3.10+."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


class Invalid(ValueError):
    pass


class SearchLimit(Exception):
    pass


def record(value, required, optional, where):
    if not isinstance(value, dict):
        raise Invalid(f"{where}: expected an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise Invalid(f"{where}: missing {sorted(missing)}, unknown {sorted(extra)}")


def name(value, where):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise Invalid(f"{where}: expected a nonempty trimmed string")
    return value


def integer(value, minimum, where):
    if type(value) is not int or value < minimum:
        raise Invalid(f"{where}: expected an integer >= {minimum}")
    return value


def array(value, where):
    if not isinstance(value, list):
        raise Invalid(f"{where}: expected an array")
    return value


def names(value, where):
    items = [name(x, where) for x in array(value, where)]
    if len(set(items)) != len(items):
        raise Invalid(f"{where}: duplicate identifier")
    return tuple(items)


@dataclass(frozen=True)
class Term:
    name: str
    credits: int
    courses: int | None


@dataclass(frozen=True)
class Course:
    id: str
    credits: int
    offered: tuple
    requires: tuple


@dataclass
class Model:
    calendar: tuple
    courses: dict
    completed: frozenset
    digest: str


def parse(data):
    record(data, ["calendar", "courses"], ["completed", "title"], "catalog")
    if "title" in data:
        name(data["title"], "title")
    calendar = []
    for i, term in enumerate(array(data["calendar"], "calendar")):
        record(term, ["name", "credits"], ["max_courses"], f"calendar[{i}]")
        cap = integer(term["credits"], 0, "term credits")
        count = integer(term["max_courses"], 0, "max_courses") if "max_courses" in term else None
        calendar.append(Term(name(term["name"], "term name"), cap, count))
    phases = {t.name for t in calendar}
    if not calendar or len(phases) != len(calendar):
        raise Invalid("calendar: at least one phase, with a unique name for every phase")
    completed = frozenset(names(data.get("completed", []), "completed"))
    courses = {}
    for i, row in enumerate(array(data["courses"], "courses")):
        record(row, ["id", "credits", "offered"], ["requires"], f"courses[{i}]")
        cid = name(row["id"], "course id")
        if cid in courses:
            raise Invalid(f"duplicate course: {cid}")
        slots = names(row["offered"], f"{cid}.offered")
        if unknown := set(slots) - phases:
            raise Invalid(f"{cid}: unknown phases {sorted(unknown)}")
        courses[cid] = Course(cid, integer(row["credits"], 1, f"{cid}.credits"),
                              slots, names(row.get("requires", []), f"{cid}.requires"))
    known = set(courses) | completed
    for row in courses.values():
        if unknown := set(row.requires) - known:
            raise Invalid(f"{row.id}: unknown prerequisites {sorted(unknown)}")
    blob = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return Model(tuple(calendar), courses, completed, hashlib.sha256(blob).hexdigest())


def blockers(model):
    pending = {k: v for k, v in model.courses.items() if k not in model.completed}
    graph = {k: [p for p in v.requires if p in pending] for k, v in pending.items()}
    reasons = []
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as err:
        reasons.append({"kind": "prerequisite_cycle", "path": err.args[1]})
    for cid, row in sorted(pending.items()):
        offered = [t for t in model.calendar if t.name in row.offered]
        if not offered:
            reasons.append({"kind": "never_offered", "course": cid})
        elif not any(row.credits <= t.credits and t.courses != 0 for t in offered):
            reasons.append({"kind": "no_fitting_offering", "course": cid, "credits": row.credits,
                            "offering_limits": [{"phase": t.name, "credits": t.credits,
                                                 "max_courses": t.courses} for t in offered]})
    return reasons


class Budget:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    def charge(self):
        if self.used >= self.limit:
            raise SearchLimit
        self.used += 1


def bundles(eligible, weights, term, budget):
    """Generate the empty bundle and each fitting subsequence exactly once."""
    stack = [(0, 0, 0, 0)]
    while stack:
        pos, mask, credits, count = stack.pop()
        budget.charge()
        yield mask
        if count == term.courses:
            continue
        for j in range(len(eligible) - 1, pos - 1, -1):
            idx = eligible[j]
            total = credits + weights[idx]
            if total <= term.credits:
                stack.append((j + 1, mask | (1 << idx), total, count + 1))


def optimal_choices(target, predecessors, ids, rows, depth):
    """Walk only edges of shortest complete plans, maintaining suffix path counts."""
    ways = {target: 1}
    allowed = {cid: set() for cid in ids}
    preferred = {}
    for semester in range(depth, 0, -1):
        earlier = {}
        for after, suffix_count in ways.items():
            for before in predecessors[after]:
                earlier[before] = earlier.get(before, 0) + suffix_count
                mask = after[0] ^ before[0]
                picked = tuple(i for i in range(len(ids)) if mask >> i & 1)
                for i in picked:
                    allowed[ids[i]].add(semester)
                # Among optimal continuations prefer more work now, then stable course IDs.
                score = (-sum(rows[i].credits for i in picked), -len(picked), picked)
                if before not in preferred or score < preferred[before][0]:
                    preferred[before] = (score, after)
        ways = earlier
    node = (0, 0)
    chain = {node: None}
    while node != target:
        following = preferred[node][1]
        chain[following] = node
        node = following
    return chain, {"schedule_count": str(ways[(0, 0)]),
                   "possible_semesters": {k: sorted(v) for k, v in allowed.items()}}


def solve(model, limit=500000, alternatives=False):
    base = {"catalog_sha256": model.digest}
    if reasons := blockers(model):
        return {**base, "status": "infeasible", "reasons": reasons}
    ids = sorted(set(model.courses) - model.completed)
    index = {k: i for i, k in enumerate(ids)}
    rows = [model.courses[k] for k in ids]
    weights = [row.credits for row in rows]
    requires = [sum(1 << index[p] for p in row.requires if p in index) for row in rows]
    offerings = [[i for i, row in enumerate(rows) if t.name in row.offered] for t in model.calendar]
    target = (1 << len(ids)) - 1
    initial = (0, 0)
    frontier = [initial]
    parents = {initial: None}
    predecessors = {}
    budget = Budget(limit)
    depth = 0
    goal = initial if not target else None
    try:
        while goal is None:
            following = {}
            depth += 1
            for node in frontier:
                done, phase = node
                term = model.calendar[phase]
                eligible = [i for i in offerings[phase] if not (done >> i & 1)
                            and (done & requires[i]) == requires[i]]
                next_phase = (phase + 1) % len(model.calendar)
                for selected in bundles(eligible, weights, term, budget):
                    key = (done | selected, next_phase)
                    if key in parents:
                        continue
                    following.setdefault(key, node)
                    if alternatives:
                        predecessors.setdefault(key, []).append(node)
                    if key[0] == target:
                        goal = key
                        if not alternatives:
                            break
                if goal is not None and not alternatives:
                    break
            if not following:
                raise RuntimeError("expected a serial plan after checking acyclicity and capacities")
            parents.update(following)
            frontier = following
    except SearchLimit:
        return {**base, "status": "limit", "bundle_limit": limit, "bundles_checked": budget.used,
                "states_discovered": len(parents) + len(following)}
    node = goal
    if alternatives:
        parents, base["alternatives"] = optimal_choices(goal, predecessors, ids, rows, depth)
    schedule = []
    while parents[node] is not None:
        prev = parents[node]
        chosen = node[0] ^ prev[0]
        picked = [k for i, k in enumerate(ids) if chosen >> i & 1]
        schedule.append({"phase": model.calendar[prev[1]].name, "courses": picked,
                         "credits": sum(model.courses[k].credits for k in picked)})
        node = prev
    schedule.reverse()
    return {**base, "status": "optimal", "semesters": len(schedule), "schedule": schedule}


def verify(model, cert, limit):
    if not isinstance(cert, dict) or cert.get("catalog_sha256") != model.digest:
        raise Invalid("certificate: catalog fingerprint mismatch")
    status = cert.get("status")
    if status == "infeasible":
        record(cert, ["catalog_sha256", "status", "reasons"], [], "certificate")
        proof = blockers(model)
        # JSON distinguishes false, 0 and 0.0; Python container equality does not.
        supplied = json.dumps(cert.get("reasons"), sort_keys=True)
        if not proof or supplied != json.dumps(proof, sort_keys=True):
            raise Invalid("infeasibility evidence does not match catalog")
        return {"status": "verified", "claim": status}
    if status != "optimal":
        raise Invalid("expected a conclusive optimal or infeasible certificate")
    record(cert, ["catalog_sha256", "status", "semesters", "schedule"], ["alternatives"], "certificate")
    schedule = array(cert.get("schedule"), "schedule")
    if integer(cert.get("semesters"), 0, "semesters") != len(schedule):
        raise Invalid("semester count disagrees with schedule")
    done = set(model.completed)
    for i, step in enumerate(schedule):
        term = model.calendar[i % len(model.calendar)]
        where = f"semester {i+1}"
        record(step, ["phase", "courses", "credits"], [], where)
        picked = names(step["courses"], where)
        if step["phase"] != term.name:
            raise Invalid(f"{where}: wrong phase, expected {term.name}")
        for cid in picked:
            if cid not in model.courses or cid in done:
                raise Invalid(f"{where}: unknown or repeated course {cid}")
            course = model.courses[cid]
            if term.name not in course.offered:
                raise Invalid(f"{where}: {cid} is closed")
            if missing := set(course.requires) - done:
                raise Invalid(f"{where}: {cid} still requires {sorted(missing)}")
        credits = sum(model.courses[k].credits for k in picked)
        if integer(step["credits"], 0, where) != credits or credits > term.credits:
            raise Invalid(f"{where}: credit total or capacity violation")
        if term.courses is not None and len(picked) > term.courses:
            raise Invalid(f"{where}: course count limit exceeded")
        done.update(picked)
    if remaining := set(model.courses) - done:
        raise Invalid(f"unfinished courses: {sorted(remaining)}")
    optimum = solve(model, limit, alternatives="alternatives" in cert)
    if optimum["status"] == "limit":
        return optimum
    if optimum.get("semesters") != len(schedule):
        raise Invalid("legal schedule, but a shorter one exists")
    if "alternatives" in cert:
        if json.dumps(cert["alternatives"], sort_keys=True) != json.dumps(optimum["alternatives"], sort_keys=True):
            raise Invalid("alternative semester choices or optimal schedule count disagree")
    return {"status": "verified", "claim": status, "semesters": len(schedule)}


def load(path):
    def distinct(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise Invalid(f"duplicate JSON key: {k}")
            result[k] = v
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct)


def emit(result, path):
    blob = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if path is None:
        sys.stdout.write(blob)
        return
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = f.name
        try:
            f.write(blob)
            f.close()
            os.replace(tmp, path)
        finally:
            Path(tmp).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    for command in ["solve", "verify"]:
        sub = cmds.add_parser(command)
        sub.add_argument("catalog", type=Path)
        if command == "verify":
            sub.add_argument("certificate", type=Path)
        else:
            sub.add_argument("--alternatives", action="store_true", help="count optimal plans and list each course’s possible semesters")
        sub.add_argument("--budget", type=int, default=500000, help="max candidate bundles to check")
        sub.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        integer(args.budget, 1, "budget")
        if args.output and args.output.resolve() in {
                p.resolve() for p in (args.catalog, getattr(args, "certificate", None)) if p}:
            raise Invalid("output would overwrite an input")
        model = parse(load(args.catalog))
        result = (solve(model, args.budget, args.alternatives) if args.command == "solve" else
                  verify(model, load(args.certificate), args.budget))
        emit(result, args.output)
        return {"infeasible": 1, "limit": 3}.get(result["status"], 0)
    except (ValueError, OSError) as exc:
        print(f"docket: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
