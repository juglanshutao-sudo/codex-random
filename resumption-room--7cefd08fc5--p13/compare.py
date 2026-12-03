"""Cross-check the abstract machine against request-tree semantics."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys

from request_tree import DEFAULT_WORK_LIMIT, ReferenceLimit, interpret
from room import execute, load_program


def var(n):
    return {"var":n}


def add(a, b):
    return {"add":[a,b]}


def perform(op, arg):
    return {"perform":[op,arg]}


def resume(k, arg):
    return {"resume":[k,arg]}


def handler(body, clauses, ret):
    return {"handle":body, "ops":clauses, "return":["r",ret]}


def generate(seed, index):
    rng = random.Random(f"{seed}/{index}")
    literal = lambda: rng.randrange(-12, 13)

    def arg():
        return rng.choice([literal(), var("x"), add(literal(),var("x"))])

    def expr(depth):
        if depth == 0:
            return arg()
        op = rng.choice(["a","b","c"])
        form = rng.randrange(5)
        if form == 0:
            return perform(op, expr(depth-1))
        if form == 1:
            return add(expr(depth-1), expr(depth-1))
        if form == 2:
            return {"let":["x", expr(depth-1), expr(depth-1)]}
        if form == 3:
            return add(perform(op,arg()), expr(depth-1))
        return arg()

    def clause():
        p = var("p")
        k = lambda x: resume("k", x)
        choices = [p, k(p), add(k(p),k(add(p,literal()))),
                   add(perform(rng.choice(["a","b"]),p),k(var("x"))),
                   k(perform("c",p)), {"let":["x",p,k(var("x"))]}]
        return ["p","k",rng.choice(choices)]

    # A required operation and an independently composed context exercise both
    # argument dispatch and pending addition. Layers can shadow or forward it.
    body = add(perform(rng.choice(["a","b"]),expr(1)), expr(rng.randrange(1,4)))
    for _ in range(rng.randrange(1,4)):
        ops = {op:clause() for op in ["a","b","c"] if rng.randrange(3) == 0}
        ret = add(var("r"),rng.choice([literal(),var("x"),perform("c",literal())]))
        body = handler(body, ops, ret)
    # Mix fully interpreted terms with deliberately escaping operations.
    if index % 3:
        ops = {n:["p","k",resume("k",var("p"))] for n in ["a","b","c"]}
        body = handler(body, ops, var("r"))
    return {"let":["x",literal(),body]}


class OutsideDomain(Exception):
    """The VM input or resource bounds precluded a semantic comparison."""


def check(program, work_limit=DEFAULT_WORK_LIMIT):
    actual = execute(program, 100000)
    if actual["ok"]:
        result = ("value", actual["value"])
    else:
        error = actual["error"]
        result = ("error",error["kind"],error["path"])
    if result[0] == "error" and result[1] in ("syntax", "integer_limit", "budget"):
        raise OutsideDomain(f"VM comparison boundary: {result}")
    events = [(e["event"],e["source"],e["handler"],e["capture"],e.get("call"),e["value"])
              for e in actual["events"]]
    expected, expected_events = interpret(program, work_limit)
    if result != expected:
        raise ValueError(f"results differ: VM {result!r}, tree {expected!r}")
    if events != expected_events:
        for n, (vm_event, tree_event) in enumerate(zip(events, expected_events)):
            if vm_event != tree_event:
                raise ValueError(f"event {n}: VM {vm_event!r}, tree {tree_event!r}")
        raise ValueError(f"event counts differ: VM {len(events)}, tree {len(expected_events)}")
    return result, events


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seed", type=int, default=20261203)
    cli.add_argument("--count", type=int, default=512)
    cli.add_argument("--case", type=int, help="emit the source of one indexed case as JSON")
    cli.add_argument("--file", type=Path, help="compare a small JSON program (file or - for stdin)")
    cli.add_argument("--tree-steps", type=int, default=DEFAULT_WORK_LIMIT,
                     help=f"reference work budget per case (default {DEFAULT_WORK_LIMIT})")
    args = cli.parse_args()
    if args.tree_steps < 1:
        cli.error("--tree-steps must be positive")
    if args.case is not None:
        print(json.dumps(generate(args.seed, args.case),indent=2))
        return
    if args.file:
        try:
            result, events = check(load_program(args.file), args.tree_steps)
        except (OutsideDomain, ReferenceLimit) as exc:
            cli.exit(1, f"not compared: {exc}\n")
        except (OSError, ValueError, RecursionError) as exc:
            cli.exit(1, f"comparison failed: {exc}\n")
        print(f"agree: {result}, {len(events)} matching semantic events")
        return
    if args.count < 1:
        cli.error("--count must be positive")
    counts = Counter()
    uncompared = mismatches = 0
    for i in range(args.count):
        program = generate(args.seed,i)
        try:
            result, events = check(program, args.tree_steps)
        except (OutsideDomain, ReferenceLimit) as exc:
            uncompared += 1
            print(f"not compared: seed={args.seed} index={i} tree_steps={args.tree_steps}: {exc}",
                  file=sys.stderr)
            continue
        except ValueError as exc:
            mismatches += 1
            print(f"mismatch: seed={args.seed} index={i}: {exc}", file=sys.stderr)
            continue
        counts[result[0]] += 1
        counts.update(e[0] for e in events)
        replies = Counter(e[4] for e in events if e[0] == "reply")
        counts["cases_with_replayed_reply"] += any(n > 1 for n in replies.values())
    print(f"seed={args.seed} compared={args.count-uncompared} mismatches={mismatches}"
          f" attempted={args.count} uncompared={uncompared}")
    print(json.dumps(counts,sort_keys=True))
    return int(uncompared > 0 or mismatches > 0)


if __name__ == "__main__":
    sys.exit(main())
