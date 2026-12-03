#!/usr/bin/env python3
"""Run a Semispace Crossing program, optionally with a stable-ID semantic oracle."""
import argparse
import json
import sys
from pathlib import Path

from audit import AuditError, TraceOracle
from semispace import Fault, Forward, Heap, Ref, show


def replay(source, capacity, verify=False, keep_going=False):
    heap = Heap(capacity)
    model = TraceOracle(capacity) if verify else None
    steps = []
    for lineno, raw in enumerate(source.splitlines(), 1):
        instruction = raw.partition("#")[0].strip()
        if not instruction:
            continue
        tokens = instruction.split()
        count = len(heap.collections)
        row = dict(line=lineno, instruction=instruction)
        try:
            row["result"] = heap.run(tokens)
        except Fault as exc:
            row["error"] = str(exc)
        row["collections"] = heap.collections[count:]
        row["space"] = "B" if heap.base else "A"
        row["used"] = heap.free - heap.base
        row["roots"] = {k: show(v) for k, v in sorted(heap.roots.items())}
        if model is not None:
            model.check_step(tokens, row, lineno)
            for gc in model.collections:
                for move in gc["moves"]:
                    if heap.arena[move["old"]] != Forward(Ref(move["new"])):
                        raise AuditError(f"line {lineno}: wrong forwarding header at @{move['old']}")
            graph, addresses = heap.graph(with_addresses=True)
            reference, ids = model.graph(with_ids=True)
            if graph != reference or addresses != [model.locations[key] for key in ids]:
                raise AuditError(f"stable-ID heap graph disagrees at line {lineno}: {instruction}")
        steps.append(row)
        if "error" in row and not keep_going:
            break
    report = dict(capacity=capacity, steps=steps, graph=heap.graph(), verified=verify)
    if model is not None:
        report["audit"] = model.counts()
    return report


def render(report):
    lines = [f"SEMISPACE CROSSING  |  {report['capacity']} words per space"]
    for s in report["steps"]:
        lines.append(f"\nL{s['line']:02}  {s['instruction']}")
        for gc in s["collections"]:
            lines.append(f"  GC ({gc['reason']})  base {gc['old_base']} -> {gc['new_base']}"
                         f"  |  {gc['used_before']} occupied -> {gc['live']} live words")
            for e in gc["events"]:
                detail = e.get("source", "")
                if "old" in e:
                    detail += f"  @{e['old']} -> @{e['new']}"
                if "object" in e:
                    detail += f"@{e['object']}"
                lines.append(f"    scan={e['scan']:>3} free={e['free']:>3}  {e['kind']:<8} {detail}".rstrip())
        if "error" in s:
            lines.append("  ERROR  " + s["error"])
        elif s["result"] is not None:
            lines.append("  => " + json.dumps(s["result"], ensure_ascii=False))
        roots = "  ".join(f"{k}={v}" for k, v in s["roots"].items()) or "(empty)"
        lines.append(f"  {s['space']} [{s['used']}/{report['capacity']}]  {roots}")
    lines.append("\nReachable graph (BFS labels, field order preserved)")
    lines.append(json.dumps(report["graph"], ensure_ascii=False))
    if report["verified"]:
        counts = report["audit"]
        lines.append(f"Stable-ID cross-check passed for {len(report['steps'])} instructions. "
                     f"Audited {counts['collections']} collections and {counts['events']} events.")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("program", help="UTF-8 .heap file, or - for stdin")
    p.add_argument("--capacity", type=int, default=20, help="words in each semispace (default 20)")
    p.add_argument("--json", action="store_true", help="write structured trace on stdout")
    p.add_argument("--verify", action="store_true", help="check every instruction against the independent model")
    p.add_argument("--keep-going", action="store_true", help="resume after program errors; exit status remains 2")
    args = p.parse_args()
    try:
        source = sys.stdin.read() if args.program == "-" else Path(args.program).read_text(encoding="utf-8")
        report = replay(source, args.capacity, args.verify, args.keep_going)
    except (OSError, UnicodeError, Fault) as exc:
        p.exit(2, f"{p.prog}: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
    return 2 if any("error" in row for row in report["steps"]) else 0


if __name__ == "__main__":
    sys.exit(main())
