#!/usr/bin/env python3
"""Finite uncertain clock: solve, replay, and dispatch from live observations."""
import argparse
import json
from math import prod
import sys
from pathlib import Path
from model import Invalid, Network, load, parse
from game import check
from dispatch import execute, read_observation, replay


def dump(obj, path=None):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    if path:
        Path(path).write_text(text, encoding="utf-8")
    else:
        print(text, end="")


def explain_core(net, slots, nodes):
    def solve(rules):
        return check(Network({**net.raw, "rules": rules}), slots, nodes)["status"]
    rules = list(net.raw["rules"])
    first = solve(rules)
    result = {"initial_status": first}
    if first != "UNCONTROLLABLE":
        return result
    tests = []
    for item in list(rules):
        rest = [r for r in rules if r["id"] != item["id"]]
        status = solve(rest)
        tests.append({"without": item["id"], "retained_at_test": [r["id"] for r in rest], "status": status})
        if status == "UNCONTROLLABLE":
            rules = rest
    return {**result, "sufficient_rule_ids": [r["id"] for r in rules], "tests": tests,
            "inclusion_minimal": all(t["status"] != "UNKNOWN" for t in tests),
            "fixed_background": ["horizon", "all_activations", "all_required_events", "observation_order"]}


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("check", "core", "replay", "dispatch", "verify-counter", "compact"):
        p = commands.add_parser(cmd)
        p.add_argument("network")
        if cmd in ("check", "core"):
            p.add_argument("--schedule-budget", type=int, default=100000)
            p.add_argument("--game-budget", type=int, default=60000)
        else:
            p.add_argument("policy")
        if cmd in ("check", "core", "replay", "verify-counter", "compact"):
            p.add_argument("--out")
        if cmd == "verify-counter":
            p.add_argument("--verify-budget", type=int, default=2000000)
        if cmd == "replay":
            p.add_argument("--replay-budget", type=int, default=100000, help="maximum world-ticks")
            group = p.add_mutually_exclusive_group(required=True)
            group.add_argument("--durations", help='JSON object, e.g. {"Ready":4}')
            group.add_argument("--all", action="store_true")
        if cmd == "dispatch":
            p.add_argument("--observations", help="JSONL file; otherwise read stdin")
            p.add_argument("--interactive", action="store_true", help="prompt for event IDs each tick")
    args = parser.parse_args()
    net = Network(load(args.network))
    if args.cmd in ("check", "core"):
        if min(args.schedule_budget, args.game_budget) < 0:
            raise Invalid("budgets must be nonnegative")
        fn = check if args.cmd == "check" else explain_core
        result = fn(net, args.schedule_budget, args.game_budget)
        dump(result, args.out)
        if args.out:
            print(result.get("status") or result["initial_status"], args.out)
        return
    policy = load(args.policy)
    if args.cmd == "compact":
        from strategy import compact
        dump(compact(net, policy), args.out)
        return
    if args.cmd == "verify-counter":
        from certificate import verify
        dump(verify(net, policy, args.verify_budget), args.out)
        return
    if args.cmd == "replay":
        from dispatch import driver
        from strategy import check_header
        check_header(net, policy)
        if args.replay_budget < 0:
            raise Invalid("replay budget must be nonnegative")
        single = None if args.all else parse(args.durations)
        if not args.all:
            driver(net, single)
        count = prod(l.high - l.low + 1 for l in net.links) if args.all else 1
        required = count * (net.h + 1)
        result = dict(required_steps=required, replay_budget=args.replay_budget, verified=0)
        if required > args.replay_budget:
            dump({**result, "status": "UNKNOWN", "reason": "world-tick budget exceeded"}, args.out)
            return
        if args.all:
            worlds = (dict(zip(net.events, w)) for w in net.scenarios())
        else:
            worlds = (single,)
        from strategy import Program
        program = Program(net, policy)
        runs = [replay(net, program, world) for world in worlds]
        dump({**result, "status": "VERIFIED", "verified": len(runs), "runs": runs}, args.out)
        return
    if args.interactive and args.observations:
        raise Invalid("choose either interactive or file observations")
    stream = open(args.observations, encoding="utf-8") if args.observations else sys.stdin
    def observe(tick, previous):
        if not args.interactive:
            return read_observation(stream, tick)
        print(f"t={tick} signals (comma-separated or Enter for none)> ", end="", file=sys.stderr, flush=True)
        line = stream.readline()
        if not line:
            raise Invalid("interactive input ended")
        return [x.strip() for x in line.strip().split(",")] if line.strip() else []
    try:
        final = execute(net, policy, observe, lambda row: print(json.dumps(row), flush=True))
        if args.observations and any(row.strip() for row in stream):
            raise Invalid("extra observations after horizon")
        print(json.dumps({"finished": final}), flush=True)
    finally:
        if args.observations:
            stream.close()


if __name__ == "__main__":
    try:
        cli()
    except (ValueError, OSError) as exc:
        print(f"clock: {exc}", file=sys.stderr)
        sys.exit(2)
