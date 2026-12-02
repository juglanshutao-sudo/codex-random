#!/usr/bin/env python3
"""Solve a named permutation puzzle or verify a saved chain against its input."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from audit import playback, query, verify
from core import Budget, Invalid, Limit, construct, instance, inverse, require, then

MAX_FILE = 4 * 1024 * 1024


def load(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "duplicate JSON key")
            result[k] = v
        return result
    with path.open("rb") as stream:
        data = stream.read(MAX_FILE + 1)
    require(len(data) <= MAX_FILE, "file exceeds 4 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def save(path, obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_FILE:
        raise Limit("chain exceeds 4 MiB export budget")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            temp.write(data)
            temp.flush()
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    for name in ("solve", "check"):
        cmd = subs.add_parser(name)
        cmd.add_argument("instance", type=Path)
        if name == "solve":
            cmd.add_argument("--save", type=Path, help="save an independently checkable chain")
        else:
            cmd.add_argument("chain", type=Path)
        cmd.add_argument("--budget", type=int, default=500000, help="operation cap (default 500000)")
        cmd.add_argument("--steps", type=int, default=32, help="maximum expanded playback steps 0..10000")
    options = parser.parse_args()
    try:
        budget = Budget(options.budget)
        require(0 <= options.steps <= 10000, "steps outside 0..10000")
        points, moves, target = instance(load(options.instance))
        if options.cmd == "solve":
            if options.save:
                require(options.save.resolve() != options.instance.resolve(), "chain output aliases input")
            proof = construct(points, moves, budget)
        else:
            proof = load(options.chain)
        checked = verify(points, moves, proof, budget)
        report = query(points, target, proof, checked)
        report["chain_verified"] = True
        if "program" in report:
            steps, complete = playback(proof["words"], report["program"], options.steps, budget)
            state = tuple(range(len(points)))
            for step in steps:
                move = moves[step["move"]]
                state = then(state, move if step["direction"] == 1 else inverse(move))
                step["images"] = [points[i] for i in state]
            require(not complete or state == target, "expanded playback misses target")
            report.update(steps=steps, playback_complete=complete)
        if options.cmd == "solve" and options.save:
            save(options.save, proof)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Limit as exc:
        print(json.dumps({"status": "unknown", "reason": str(exc)}), file=sys.stderr)
        return 3
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
