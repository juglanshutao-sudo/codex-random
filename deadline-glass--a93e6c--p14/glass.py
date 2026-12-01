#!/usr/bin/env python3
"""Deadline Glass • replayable single-CPU scheduling exercises."""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
import sys
import tempfile

from demand import FiniteDemand, interval
from engine import FORMAT, account, first_difference, load_json, rank, simulate, snapshot


def atomically_save(path, trace, replace=False):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8",
                                     delete=False) as handle:
        tmp = Path(handle.name)
    try:
        with tmp.open("w", encoding="utf-8") as out:
            json.dump(trace, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
        if replace:
            os.replace(tmp, path)
        else:
            try:
                os.link(tmp, path)
            except FileExistsError:
                raise ValueError(f"output already exists: {path}; choose a new file or use --replace") from None
    finally:
        tmp.unlink(missing_ok=True)


def read_trace(path):
    trace = load_json(path)
    if not isinstance(trace, dict) or trace.get("format") != FORMAT:
        raise ValueError(f"expected a recorded {FORMAT} trace")
    if "policy" not in trace or "scenario" not in trace:
        raise ValueError("trace lacks policy or scenario")
    expected = simulate(trace["scenario"], trace["policy"])
    def canonical(record):
        return json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":"))
    if canonical(trace) != canonical(expected):
        raise ValueError("recorded trace disagrees with its scenario; regenerate it with run")
    return trace


def id_or_idle(name):
    return name if name is not None else "IDLE"


def show_summary(trace):
    grouped = defaultdict(list)
    for job in trace["jobs"]:
        grouped[job["task"]].append(job)
    horizon = trace["scenario"]["horizon"]
    busy = sum(s["end"] - s["start"] for s in trace["segments"] if s["job"] is not None)
    print(f"{trace['policy'].upper()}   window [0,{horizon}]   CPU busy {busy}/{horizon}")
    misses = trace["first_misses"]
    if misses:
        print("First deadline miss at", misses[0]["t"], "  " +
              ", ".join(f"{e['job']} (owed {e['remaining']})" for e in misses))
    else:
        print(f"No deadline miss observed through {horizon}.")
    print("task  released  completed  missed  pending  max completed response")
    for task in sorted(trace["scenario"]["tasks"], key=lambda x: x["id"]):
        name = task["id"]
        rows = grouped[name]
        responses = [j["response"] for j in rows if j["finish"] is not None]
        misses = sum(j["miss_remaining"] is not None for j in rows)
        print(name, len(rows), len(responses), misses, len(rows)-len(responses),
              max(responses, default="—"), sep="  ")


def select_scenario(args):
    spec = load_json(args.scenario)
    if args.horizon is not None:
        if not isinstance(spec, dict):
            raise ValueError("scenario must be an object")
        spec["horizon"] = args.horizon
    return spec


def do_run(args):
    if args.replace and not args.out:
        raise ValueError("--replace requires an --out path")
    trace = simulate(select_scenario(args), args.policy)
    if args.out:
        if Path(args.out).resolve() == Path(args.scenario).resolve():
            raise ValueError("choose a trace path different from the scenario")
        atomically_save(args.out, trace, args.replace)
    show_summary(trace)


def do_compare(args):
    spec = select_scenario(args)
    edf, fp = (simulate(spec, policy) for policy in ("edf", "fp"))
    show_summary(edf)
    print()
    show_summary(fp)
    diff = first_difference(edf, fp)
    if diff:
        t, left, right = diff
        print(f"\nFirst different dispatch at {t}   EDF {id_or_idle(left)}   FP {id_or_idle(right)}")
    else:
        print("\nBoth policies used the same CPU intervals in this window.")


def show_interval(report):
    start, end = report["start"], report["end"]
    print(f"Interval [{start},{end})   demand {report['demand']}   capacity {report['capacity']}")
    for row in report["rows"]:
        print(f"  {row['task']}  #{row['first']}..#{row['last']}  {row['count']} x {row['cost']} = {row['demand']}")
    if report["excess"] > 0:
        print(f"Overload witness: at least {report['excess']} units cannot fit by {end} on one CPU.")
    else:
        print(f"Spare capacity against contained demand: {-report['excess']}.")


def do_pressure(args):
    spec = load_json(args.scenario)
    analysis = FiniteDemand(spec, args.through)
    if args.interval is not None:
        start, end = args.interval
        if end > analysis.through:
            raise ValueError("interval end exceeds --through")
        show_interval(interval(spec, start, end))
        return
    witness = analysis.first()
    if witness is None:
        print(f"No interval with excess contained demand through {analysis.through} "
              f"(job deadlines in the window: {len(analysis.jobs)}).")
    else:
        print(f"Earliest overload endpoint through {analysis.through}: {witness['end']}")
        show_interval(witness)


def do_budget(args):
    analysis = FiniteDemand(load_json(args.scenario), args.through)
    result = analysis.budget(args.task)
    print(f"Finite-window demand budget for {args.task}, through {analysis.through}. All other costs fixed.")
    if result["status"] == "other_overload":
        print("Other work already exceeds capacity with the selected task's cost set to 0.")
    elif result["status"] == "no_deadline":
        print("No selected job has a deadline in this window; these inequalities impose no finite upper bound.")
        return
    else:
        limit = result["limit"]
        print(f"Maximum integer execution cost satisfying all interval demand inequalities: {limit}")
        if limit == 0:
            print("Every positive execution cost violates at least one interval.")
        print(f"First failing cost {limit+1}:")
    show_interval(result["witness"])


def do_replay(trace, args):
    horizon = trace["scenario"]["horizon"]
    lo, hi = args.start, args.end if args.end is not None else horizon
    if not 0 <= lo <= hi <= horizon:
        raise ValueError(f"choose 0 <= from <= to <= {horizon}")
    print(f"{trace['policy'].upper()} events [{lo},{hi}]")
    for e in trace["events"]:
        if lo <= e["t"] <= hi:
            detail = " ".join(f"{k}={v}" for k, v in e.items() if k not in ("t", "kind", "job"))
            print(f"{e['t']:>6}  {e['kind']:<13} {id_or_idle(e['job'])} {detail}".rstrip())
    print(f"CPU intervals [{lo},{hi})")
    for s in trace["segments"]:
        a, b = max(s["start"], lo), min(s["end"], hi)
        if a < b:
            print(f"  [{a},{b})  {id_or_idle(s['job'])}")


def do_at(trace, args):
    current, ready = snapshot(trace, args.time)
    state = "END OF WINDOW" if args.time == trace["scenario"]["horizon"] else id_or_idle(current)
    print(f"t={args.time}   CPU {state}")
    print("Ready in dispatch order (including running job)")
    for row in ready:
        key, release, task = row["rank"]
        flag = "  MISSED" if row["late"] else ""
        print(f"  {row['job']}  remaining={row['remaining']}  rank=({key},{release},{task}){flag}")
    if not ready:
        print("  (empty)")


def do_explain(trace, args):
    name = args.job
    if name is None:
        first = trace["first_misses"]
        if not first:
            print("No missed deadline observed. Use --job ID to inspect a particular release.")
            return
        name = first[0]["job"]
        if len(first) > 1:
            print("Simultaneous first misses:", ", ".join(e["job"] for e in first))
    job = next((j for j in trace["jobs"] if j["id"] == name), None)
    if job is None:
        raise ValueError(f"unknown job {name!r}; list available releases with jobs")
    stop, service = account(trace, job)
    print(f"{name}   released {job['release']}   absolute deadline {job['deadline']}   demand {job['budget']}")
    print(f"CPU account over [{job['release']},{stop})")
    for owner, amount in service.items():
        role = "self" if owner == name else "interference"
        print(f"  {role:12} {id_or_idle(owner)}  {amount}")
    print(f"Service received {service[name]} / {job['budget']}")
    if job["miss_remaining"] is not None:
        print(f"Deadline missed at {job['deadline']}, owed {job['miss_remaining']}.")
    elif job["finish"] is None:
        print("Deadline beyond the observation window.")
    else:
        print("Completed by the deadline.")
    if job["finish"] is None:
        print(f"Unfinished at horizon; remaining {job['remaining']}, response unknown.")
    else:
        print(f"Finish {job['finish']}   response {job['response']}   tardiness {max(0,job['finish']-job['deadline'])}")


def do_audit(trace, args):
    cohort = trace["first_misses"]
    if not cohort:
        if args.job:
            raise ValueError("this trace has no first-miss cohort")
        print(f"No deadline miss observed through {trace['scenario']['horizon']}.")
        return
    names = [e["job"] for e in cohort]
    subject = args.job if args.job is not None else names[0]
    if subject not in names:
        raise ValueError(f"choose a first-miss job from {', '.join(names)}")
    jobs = {j["id"]: j for j in trace["jobs"]}
    job = jobs[subject]
    start, due = job["release"], job["deadline"]
    policy = trace["policy"]
    print(f"First miss at {due}, cohort: {', '.join(names)}")
    print(f"Audit {subject} under {policy.upper()}   release={start}   due={due}   demand={job['budget']}")
    own_key = rank(job, policy)
    labels = ("absolute deadline" if policy == "edf" else "priority", "release", "task ID")
    served = 0
    blocked = 0
    print("CPU occupancy while the selected job was pending:")
    for seg in trace["segments"]:
        lo, hi = max(start, seg["start"]), min(due, seg["end"])
        if lo >= hi:
            continue
        owner = seg["job"]
        if owner == subject:
            reason = "selected job"
            served += hi - lo
        else:
            other_key = rank(jobs[owner], policy)
            idx = next(i for i in range(3) if own_key[i] != other_key[i])
            reason = f"{labels[idx]}: {other_key[idx]} < {own_key[idx]}"
            blocked += hi - lo
        print(f"  [{lo},{hi})  {owner}  {hi-lo}  {reason}")
    print(f"Window {due-start} = self {served} + other jobs {blocked}")
    print(f"Demand {job['budget']} = self {served} + owed {job['miss_remaining']}")
    alternative = "fp" if policy == "edf" else "edf"
    other_trace = simulate(trace["scenario"], alternative)
    for label, record in ((policy, job), (alternative, next(j for j in other_trace["jobs"] if j["id"] == subject))):
        finish = str(record["finish"]) if record["finish"] is not None else "pending at H"
        response = str(record["response"]) if record["response"] is not None else "unknown"
        print(f"  {label.upper()}  {subject}  owed at {due}={record['miss_remaining'] or 0}  "
              f"finish={finish}  response={response}")


def do_jobs(trace, args):
    if args.task and not any(t["id"] == args.task for t in trace["scenario"]["tasks"]):
        raise ValueError("unknown task")
    print("job  release  due  finish  response  remaining  owed-at-deadline")
    for j in trace["jobs"]:
        if args.task is None or j["task"] == args.task:
            print(*(j[k] if j[k] is not None else "—" for k in
                    ("id", "release", "deadline", "finish", "response", "remaining", "miss_remaining")), sep="  ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    run = cmds.add_parser("run", help="simulate one policy, optionally save a trace")
    compare = cmds.add_parser("compare", help="compare EDF and fixed priorities on one scenario")
    for p in (run, compare):
        p.add_argument("scenario", help="scenario JSON")
        p.add_argument("--horizon", type=int, help="override observation horizon")
    run.add_argument("--policy", choices=["edf", "fp"], required=True)
    run.add_argument("--out", help="destination trace JSON (new file by default)")
    run.add_argument("--replace", action="store_true", help="allow replacement of the output file")
    pressure = cmds.add_parser("pressure", help="test interval demand independent of policy")
    budget = cmds.add_parser("budget", help="bound one task's integer cost by finite-window demand")
    for p in (pressure, budget):
        p.add_argument("scenario", help="scenario JSON")
        p.add_argument("--through", type=int, help="last deadline to consider (default horizon)")
    pressure.add_argument("--interval", type=int, nargs=2, metavar=("START", "END"),
                          help="inspect one interval's contained demand")
    budget.add_argument("--task", required=True)
    replay = cmds.add_parser("replay", help="replay recorded events and CPU intervals")
    replay.add_argument("--from", dest="start", type=int, default=0)
    replay.add_argument("--to", dest="end", type=int)
    at = cmds.add_parser("at", help="inspect the ready queue just after an instant's events")
    explain = cmds.add_parser("explain", help="account for CPU service before a deadline")
    explain.add_argument("--job", help="job ID, defaults to a first miss")
    audit = cmds.add_parser("audit", help="reconstruct the first miss with dispatch reasons and the other policy")
    audit.add_argument("--job", help="select a member of the simultaneous first-miss cohort")
    jobs = cmds.add_parser("jobs", help="list per-job finish times, responses and debt")
    jobs.add_argument("--task", help="restrict to a task ID")
    for p in (replay, at, explain, jobs, audit):
        p.add_argument("trace", help="recorded trace JSON")
    at.add_argument("time", type=int)
    args = parser.parse_args()
    try:
        if args.cmd == "run":
            do_run(args)
        elif args.cmd == "pressure":
            do_pressure(args)
        elif args.cmd == "budget":
            do_budget(args)
        elif args.cmd == "compare":
            do_compare(args)
        else:
            actions = dict(audit=do_audit, replay=do_replay, at=do_at, explain=do_explain, jobs=do_jobs)
            actions[args.cmd](read_trace(args.trace), args)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
