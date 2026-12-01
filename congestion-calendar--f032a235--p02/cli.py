"""Read, schedule, export, reopen and verify a resource-constrained project."""
import argparse
import json
import os
import tempfile
from pathlib import Path

from exact import solve
from model import Project
from schedule import RULES, audit, schedule


def load_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def save_json(path, data):
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=Path(path).parent, encoding="utf-8", delete=False) as f:
        temporary = f.name
        try:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            os.unlink(temporary)
            raise
    try:
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def table(p, result):
    print(f"makespan {result['makespan']}  |  lower bound {p.bound}  |  feasible")
    print("job                    start   end")
    for i in sorted(range(len(p.ids)), key=lambda i: (result["start"][p.ids[i]], p.ids[i])):
        key = p.ids[i]
        start = result["start"][key]
        print(f"{key:21} {start:6} {start + p.dur[i]:5}")
    print("resource               peak / cap    full-capacity intervals [start,end)")
    for r, cap in zip(p.resources, p.cap):
        line = result["load"][r]
        active = None
        spans = []
        for t, used in enumerate(line + [-1]):
            if used == cap and active is None:
                active = t
            if used != cap and active is not None:
                spans.append(f"[{active},{t})")
                active = None
        print(f"{r:21} {max(line):4} / {cap:<4}   {' '.join(spans) or 'none'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sched = sub.add_parser("plan", help="build a feasible schedule and show bottleneck periods")
    sched.add_argument("project")
    sched.add_argument("--rule", choices=RULES, default="switch")
    sched.add_argument("--threshold", type=float, default=4)
    sched.add_argument("--seed", type=int)
    sched.add_argument("--out", help="write schedule, occupancy and selection trace to JSON")
    check = sub.add_parser("check", help="reopen a schedule and reconstruct its occupancy")
    check.add_argument("project")
    check.add_argument("schedule")
    oracle = sub.add_parser("exact", help="enumerate topological sequences for a small project")
    oracle.add_argument("project")
    oracle.add_argument("--budget", type=int, default=50000)
    args = parser.parse_args()
    try:
        p = Project.read(load_json(args.project))
        if args.cmd == "exact":
            print(json.dumps(solve(p, args.budget), ensure_ascii=False, indent=2))
            return
        if args.cmd == "plan":
            result = schedule(p, args.rule, args.threshold, args.seed, trace=True)
            audit(p, result)
            if args.out:
                if Path(args.out).resolve() == Path(args.project).resolve():
                    raise ValueError("output and project must have different paths")
                save_json(args.out, result)
        else:
            result = load_json(args.schedule)
            audit(p, result)
        table(p, result)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
