"""Two-machine permutation flow shop with directed family changeovers."""
import argparse
import itertools
import json
import random
import sys
from pathlib import Path


def integer(value, label, low, high=None):
    if type(value) is not int or value < low or (high is not None and value > high):
        bounds = f"{low}..{high}" if high is not None else f">= {low}"
        raise ValueError(f"{label} must be an integer in {bounds}")
    return value


def label(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


class Shop:
    def __init__(self, spec, scale=1):
        if not isinstance(spec, dict) or not isinstance(spec.get("jobs"), list):
            raise ValueError("expected object with jobs list")
        integer(len(spec["jobs"]), "number of jobs", 1, 80)
        self.jobs = {}
        self.scale = integer(scale, "scale", 0)
        for record in spec["jobs"]:
            if not isinstance(record, dict):
                raise ValueError("each job must be an object")
            job = label(record.get("id"), "job id")
            if job in self.jobs:
                raise ValueError(f"duplicate job id: {job}")
            self.jobs[job] = (
                label(record.get("family"), "family"),
                integer(record.get("m1"), "m1 processing time", 1),
                integer(record.get("m2"), "m2 processing time", 1),
            )
        families = {value[0] for value in self.jobs.values()}
        self.setup = []
        for machine in ["m1", "m2"]:
            tables = spec.get("setup")
            table = tables.get(machine) if isinstance(tables, dict) else None
            if not isinstance(table, dict) or set(table) != families:
                raise ValueError(f"setup.{machine} must cover every family row")
            matrix = {}
            for origin, entries in table.items():
                if not isinstance(entries, dict) or set(entries) != families:
                    raise ValueError(f"setup.{machine}.{origin} must cover every destination")
                for dest, amount in entries.items():
                    integer(amount, "changeover time", 0)
                    if origin == dest and amount:
                        raise ValueError("same-family changeover must be zero")
                    matrix[origin, dest] = amount * scale
            self.setup.append(matrix)

    def evaluate(self, order, trace=False):
        m1 = m2 = 0
        prev = None
        rows = []
        for job in order:
            family, p1, p2 = self.jobs[job]
            s1 = self.setup[0].get((prev, family), 0)
            s2 = self.setup[1].get((prev, family), 0)
            ready1 = m1
            m1 = ready1 + s1 + p1
            ready2 = max(m1, m2)
            if trace:
                rows.append({"job": job, "family": family,
                             "m1": {"setup_start": ready1, "start": ready1 + s1,
                                    "end": m1, "setup": s1, "idle_before": 0},
                             "m2": {"setup_start": ready2, "start": ready2 + s2,
                                    "end": ready2 + s2 + p2, "setup": s2, "idle_before": ready2 - m2}})
            m2 = ready2 + s2 + p2
            prev = family
        if not trace:
            return m2
        totals = {}
        for machine, idle_after in [("m1", m2 - m1), ("m2", 0)]:
            totals[machine] = {
                "processing": sum(r[machine]["end"] - r[machine]["start"] for r in rows),
                "setup": sum(r[machine]["setup"] for r in rows),
                "idle_before_jobs": sum(r[machine]["idle_before"] for r in rows),
                "idle_after_last_job": idle_after,
            }
        return {"makespan": m2, "operations": rows, "machine_totals": totals}


def starts(shop):
    def priority(job):
        _, a, b = shop.jobs[job]
        return (0, a, job) if a <= b else (1, -b, job)
    johnson = tuple(sorted(shop.jobs, key=priority))
    groups = {}
    for job in johnson:
        groups.setdefault(shop.jobs[job][0], []).append(job)
    return {"johnson": johnson, "family": tuple(itertools.chain.from_iterable(groups.values()))}


def move_stream(n, seed):
    """Index both source and destination in the complete sequence."""
    moves = [(i, j) for i in range(n) for j in range(n) if i != j and j != i - 1]
    rng = random.Random(seed)
    while moves:
        rng.shuffle(moves)
        yield from moves


def improve(shop, start, budget, seed):
    integer(budget, "budget", 1, 100000)
    order = tuple(start)
    score = initial = shop.evaluate(order)
    accepted = []
    calls = 1
    for i, j in itertools.islice(move_stream(len(order), seed), budget - 1):
        candidate = list(order)
        candidate.insert(j, candidate.pop(i))
        cost = shop.evaluate(candidate)
        calls += 1
        if cost < score:
            order, score = tuple(candidate), cost
            accepted.append({"call": calls, "from": i, "to": j, "makespan": score})
    return {"start": list(start), "start_makespan": initial, "end": list(order),
            "end_makespan": score, "calls": calls, "accepted_moves": accepted}


def exact(shop):
    if len(shop.jobs) > 8:
        return None
    best, witness, count, calls = None, None, 0, 0
    for perm in itertools.permutations(sorted(shop.jobs)):
        score = shop.evaluate(perm)
        calls += 1
        if best is None or score < best:
            best, witness, count = score, perm, 1
        elif score == best:
            count += 1
    return {"makespan": best, "witness": list(witness), "ties": count, "calls": calls}


def compare(spec, scale, budget, seed):
    shop = Shop(spec, scale)
    certificate = exact(shop)
    runs = {}
    for name, start in starts(shop).items():
        run = improve(shop, start, budget, seed)
        run["schedule"] = shop.evaluate(run["end"], trace=True)
        run["gap_pct"] = (100 * (run["end_makespan"] - certificate["makespan"])
                          / certificate["makespan"] if certificate else None)
        runs[name] = run
    return {"scale": scale, "budget": budget, "move_seed": seed, "exact": certificate,
            "runs": runs, "delta_time": runs["johnson"]["end_makespan"] - runs["family"]["end_makespan"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="UTF-8 JSON shop specification")
    parser.add_argument("--scale", type=int, default=1, help="nonnegative setup time multiplier")
    parser.add_argument("--budget", type=int, default=24, help="objective calls per search including its seed")
    parser.add_argument("--seed", type=int, default=47, help="paired move-stream seed")
    args = parser.parse_args()
    try:
        integer(args.budget, "budget", 1, 100000)
        spec = json.loads(args.file.read_text(encoding="utf8"))
        print(json.dumps(compare(spec, args.scale, args.budget, args.seed), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"tandem: {exc}\n")


if __name__ == "__main__":
    main()
