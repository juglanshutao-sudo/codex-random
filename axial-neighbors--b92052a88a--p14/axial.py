#!/usr/bin/env python3
"""CLI for exploring axial neighbors and simultaneous rewriting."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from engine import Grammar, InputError, candidates, checked_steps, rewrite, run
from diagnostics import lineage, lineage_lines, lint_lines, priority, verify_record

FORMAT = "axial-replay/1"


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise InputError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def load(path):
    with Path(path).open("rb") as stream:
        data = stream.read(4_194_305)
    if len(data) > 4_194_304:
        raise InputError("file exceeds 4 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)


def save(path, obj):
    dest = Path(path)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                         prefix=".axial-", delete=False) as f:
            name = f.name
            json.dump(obj, f, indent=2)
            f.write("\n")
        os.replace(name, dest)
    finally:
        if name is not None:
            Path(name).unlink(missing_ok=True)


def node(word, pos):
    return "—" if pos is None else f"{word[pos]}@{pos}"


def span(a, b):
    return f"[{a},{b})"


def detail(grammar, step, pos):
    index, old = step.index, step.index.word
    if not 0 <= pos < len(old):
        raise InputError(f"offset {pos} outside old word of length {len(old)}")
    if old[pos] in "[]":
        raise InputError(f"{node(old, pos)} is a structural bracket paired with offset {index.mate[pos]}; select a module")
    winner, start, end = step.rows[pos]
    tests = []
    for rule, failed in candidates(grammar, index, pos):
        state = "failed" if failed else "winner" if rule["id"] == winner else "shadowed"
        tests.append(dict(id=rule["id"], left=rule.get("left"), right=rule.get("right"),
                          outcome=state, failed=failed))
    return dict(old=old, new=step.new, position=pos, module=old[pos],
                axial=[index.prev[pos], index.follow[pos+1]],
                flat=[index.flat_prev[pos], index.flat_follow[pos+1]],
                left_path=index.trail(pos, -1), right_path=index.trail(pos, 1),
                tests=tests, winner=winner, emitted=step.new[start:end], output_span=[start, end])


def show_detail(info):
    old, pos = info["old"], info["position"]
    print(old)
    print(" " * pos + "^ " + node(old, pos))
    for key in ("flat", "axial"):
        left, right = info[key]
        print(f"{key:<6}  {node(old, left):>6}  <  {node(old, pos)}  >  {node(old, right)}")
    for side in ("left", "right"):
        visits = [f"{kind} {span(a,b)} {old[a:b]!r}" for kind, a, b in info[side + "_path"]]
        print(f"{side:6}  " + " → ".join(visits))
    for test in info["tests"]:
        left, right = test["left"] or "ANY", test["right"] or "ANY"
        reason = " (" + ", ".join(test["failed"]) + ")" if test["failed"] else ""
        print(f"  {test['outcome']:9} {test['id']:<16} {left} < {old[pos]} > {right}{reason}")
    print(f"emit    {info['emitted']!r} at new {span(*info['output_span'])} via {info['winner'] or 'identity'}")
    print(f"next    {info['new']!r}")


def ledger(step):
    old, index = step.index.word, step.index
    print(" old    flat L/R        axial L/R       decision           new span    emitted")
    for pos, (winner, a, b) in enumerate(step.rows):
        if old[pos] in "[]":
            print(f"{node(old,pos):>5}   {'':15} {'':15} {'structure':18} {span(a,b):11} {old[pos]!r}")
            continue
        flat = f"{node(old,index.flat_prev[pos])} / {node(old,index.flat_follow[pos+1])}"
        axial = f"{node(old,index.prev[pos])} / {node(old,index.follow[pos+1])}"
        print(f"{node(old,pos):>5}   {flat:15} {axial:15} {winner or 'identity':18} {span(a,b):11} {step.new[a:b]!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="cmd", required=True)
    for name, help_text in (("run", "derive and optionally save a replay"), ("inspect", "trace one old module")):
        mode = modes.add_parser(name, help=help_text)
        mode.add_argument("grammar", help="grammar JSON path")
        mode.add_argument("--axiom", help="replace the file's axiom for this run")
        if name == "run":
            mode.add_argument("--steps", type=int, default=1)
            mode.add_argument("--ledger", action="store_true", help="print every old-to-new interval")
            mode.add_argument("--save", help="atomically write a self-contained replay JSON")
        else:
            mode.add_argument("--at", type=int, required=True, help="zero-based offset including brackets")
            mode.add_argument("--generation", type=int, default=0, help="old generation to inspect")
            mode.add_argument("--json", action="store_true", help="print machine-readable evidence")
    lint = modes.add_parser("lint", help="prove rule reachability before choosing an old word")
    lint.add_argument("grammar")
    lint.add_argument("--axiom", help="replace axiom for observed firing counts")
    lint.add_argument("--steps", type=int, help="also count observed firings over this many steps")
    replay = modes.add_parser("replay", help="rederive and compare all saved generations")
    replay.add_argument("record")
    history = modes.add_parser("lineage", help="trace an emitted character and winning context across generations")
    history.add_argument("record", help="verified replay JSON")
    history.add_argument("--generation", type=int, help="start at this generation (default: last)")
    history.add_argument("--at", type=int, required=True, help="zero-based output offset")
    history.add_argument("--depth", type=int, default=3, help="maximum generations back, 0..32")
    history.add_argument("--limit", type=int, default=32, help="maximum locations to show, 1..128")
    history.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.cmd in ("replay", "lineage"):
        grammar, words = verify_record(load(args.record), FORMAT)
        if args.cmd == "lineage":
            generation = len(words)-1 if args.generation is None else args.generation
            report = lineage(grammar, words, generation, args.at, args.depth, args.limit)
            print(json.dumps(report, indent=2) if args.json else "\n".join(lineage_lines(report)))
            return
        print(f"Replay matches {len(words)} generations; final word {words[-1]!r}")
        return
    data = load(args.grammar)
    if args.axiom is not None and isinstance(data, dict):
        data["axiom"] = args.axiom
    grammar = Grammar(data)
    if args.cmd == "lint":
        print("\n".join(lint_lines(grammar, args.steps)))
        return
    for proof in priority(grammar):
        if proof["blocked_by"]:
            print(f"priority: globally unreachable {proof['rule']} (covered by {proof['blocked_by']}); see lint",
                  file=sys.stderr)
    if args.cmd == "inspect":
        checked_steps(args.generation + 1)
        old = run(grammar, args.generation)[-1]
        info = detail(grammar, rewrite(grammar, old), args.at)
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"G{args.generation} → G{args.generation+1}")
            show_detail(info)
        return
    checked_steps(args.steps)
    if args.save and Path(args.save).resolve() == Path(args.grammar).resolve():
        raise InputError("replay destination must differ from the input grammar")
    words = [grammar.axiom]
    print(f"G0  {words[0]!r}")
    for n in range(1, args.steps + 1):
        step = rewrite(grammar, words[-1])
        if args.ledger:
            ledger(step)
        words.append(step.new)
        print(f"G{n}  {step.new!r}")
    if args.save:
        save(args.save, dict(format=FORMAT, grammar=data, steps=args.steps, words=words))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError) as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(2)
