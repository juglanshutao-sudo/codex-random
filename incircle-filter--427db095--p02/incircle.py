#!/usr/bin/env python3
"""Compare planar incircle predicates and replay a rounded decision."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
import math
from pathlib import Path
import random
from statistics import median
import sys
from time import perf_counter_ns

from predicates import baseline, exact, filtered, oracle

RING = ((5,0),(3,4),(0,5),(-3,4),(-5,0),(-3,-4),(0,-5),(3,-4))


def points_from(record):
    if not isinstance(record, dict):
        raise ValueError("expected a case object")
    is_hex = "points_hex" in record
    rows = record.get("points_hex" if is_hex else "points")
    if not isinstance(rows, list) or len(rows) != 4:
        raise ValueError("expected four points in points or points_hex")
    points = []
    for i, row in enumerate(rows):
        if not isinstance(row,list) or len(row) != 2:
            raise ValueError(f"point {i+1} requires two coordinates")
        if any((not isinstance(v,str) if is_hex else type(v) not in (int,float)) for v in row):
            raise ValueError(f"point {i+1} has an invalid coordinate type")
        point = tuple(float.fromhex(v) if is_hex else float(v) for v in row)
        if not all(map(math.isfinite, point)):
            raise ValueError(f"point {i+1} requires finite binary64 coordinates")
        points.append(point)
    return points


def values(decision):
    return dict(asdict(decision), label=decision.label)


def inspect(points):
    fast = baseline(points)
    checked, why = filtered(points)
    truth = oracle(points)
    return dict(baseline=values(fast), filtered=values(checked), oracle=values(truth),
                exact_stages=why, baseline_matches=fast == truth, filtered_matches=checked == truth)


def emit(record):
    print(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False))


def replay(args):
    raw = args.file.read_text()
    if args.line is None:
        case = json.loads(raw)
    else:
        lines = raw.splitlines()
        if not 1 <= args.line <= len(lines):
            raise ValueError("line number outside file")
        case = json.loads(lines[args.line-1])
    points = points_from(case)
    result = inspect(points)
    emit(dict(id=case.get("id"), points_hex=[[v.hex() for v in p] for p in points], **result))
    return 0 if result["filtered_matches"] else 1


def moved(x, direction, steps):
    for _ in range(steps):
        x = math.nextafter(x, direction)
    return x


def cases(args):
    rng = random.Random(args.seed)
    for i in range(args.count):
        def world(point):
            return tuple(args.offset + float(v*args.scale) for v in point)

        ring = rng.sample(RING, 4)
        if ring[3][0] == 0:
            ring[3] = next(p for p in RING if p not in ring and p[0] != 0)
        local_x = float(ring[3][0]*args.scale)
        ring = [world(p) for p in ring]
        yield "ordinary", [world([rng.randint(-100,100),rng.randint(-100,100)]) for _ in range(4)], None
        yield "ring", ring, None
        for name, target in (("lower-x", -math.inf), ("higher-x", math.inf)):
            x, y = ring[3]
            yield name, [*ring[:3], (moved(x,target,args.steps),y)], None
        # Move the local x first, then add offset and compare actual input bits.
        x, y = ring[3]
        candidate = args.offset + moved(local_x, math.inf, args.steps)
        yield "local-before-offset", [*ring[:3], (candidate,y)], candidate == x
        yield "line", [world(p) for p in ((0,0),(1,2),(2,4),(3,-1))], None


def group_times(points, repetitions):
    """One warm-up per method; rotate measurement order between repetitions."""
    methods = (("baseline",baseline), ("filtered",filtered), ("always_exact",exact))
    timings = {k:[] for k, _ in methods}
    for _, method in methods:
        for pts in points:
            method(pts)
    for n in range(repetitions):
        shift = n % len(methods)
        for name, method in methods[shift:] + methods[:shift]:
            start = perf_counter_ns()
            for pts in points:
                method(pts)
            timings[name].append(perf_counter_ns() - start)
    return {k:{"batch_ns":v, "median_ns_per_case":round(median(v)/len(points))}
            for k,v in timings.items()}


def scan(args):
    if not 1 <= args.count <= 100000 or not 0 <= args.steps <= 4096:
        raise ValueError("count must be 1..100000 and steps 0..4096")
    if not 1 <= args.reps <= 99:
        raise ValueError("reps must be 1..99")
    if not 1 <= args.scale <= 2**100 or not math.isfinite(args.offset):
        raise ValueError("scale must be 1..2**100 and offset finite")
    groups = {}
    for family, pts, lost in cases(args):
        if not all(math.isfinite(v) for p in pts for v in p):
            raise ValueError("generation overflowed a coordinate")
        groups.setdefault(family,[]).append((pts,lost))
    summary = {}
    failures = []
    for family, sample in groups.items():
        stages, labels = Counter(), Counter()
        fallback = baseline_bad = filtered_bad = 0
        for i, (pts, lost) in enumerate(sample):
            raw = baseline(pts)
            checked, why = filtered(pts)
            truth = oracle(pts)
            labels[truth.label] += 1
            fallback += bool(why)
            stages.update(why)
            baseline_bad += raw != truth
            filtered_bad += checked != truth
            if raw != truth or checked != truth:
                failures.append(dict(id=f"{family}/{i}", points_hex=[[v.hex() for v in p] for p in pts],
                                     baseline=values(raw), filtered=values(checked), oracle=values(truth)))
        summary[family] = dict(n=len(sample), exact_cases=fallback,
                               exact_fraction=fallback/len(sample), exact_stages=stages,
                               truth_labels=labels, baseline_errors=baseline_bad, filtered_errors=filtered_bad,
                               timing=group_times([pts for pts,_ in sample], args.reps))
        if family == "local-before-offset":
            summary[family]["rounded_back_to_unperturbed"] = sum(lost for _,lost in sample)
    if args.failures:
        args.failures.write_text("".join(json.dumps(case)+"\n" for case in failures))
    emit(dict(config={k:getattr(args,k) for k in ("count","scale","offset","steps","seed","reps")},
              python=sys.version.split()[0], groups=summary))
    return int(any(g["filtered_errors"] for g in summary.values()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="mode", required=True)
    r = subs.add_parser("replay", help="compare one JSON case or one JSONL line")
    r.add_argument("file", type=Path)
    r.add_argument("--line", type=int, help="read a 1-based JSONL line")
    s = subs.add_parser("scan", help="measure the same samples with all three strategies")
    s.add_argument("--count", type=int, default=48, help="cases per family")
    s.add_argument("--scale", type=int, default=1, help="integer multiplier on the radius-5 template")
    s.add_argument("--offset", type=float, default=0.0, help="translate both coordinates")
    s.add_argument("--steps", type=int, default=1, help="adjacent binary64 steps")
    s.add_argument("--seed", type=int, default=271828)
    s.add_argument("--reps", type=int, default=5, help="timing repetitions")
    s.add_argument("--failures", type=Path, help="write every disagreement to JSONL")
    args = p.parse_args()
    try:
        return replay(args) if args.mode == "replay" else scan(args)
    except (ValueError, TypeError, OverflowError, OSError) as error:
        p.exit(2, f"input error: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
