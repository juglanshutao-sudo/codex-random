#!/usr/bin/env python3
"""Version Weir: replay a schedule and compare all serial orders."""
import argparse
import json
import sys

from dependencies import describe_edge
from scenario import load
from weir import analyze


def cells(values):
    return ", ".join(f"{key}={value}" for key, value in values.items()) or "(empty)"


def score(rule):
    mark = "holds" if rule["holds"] else "violated"
    return f"{cells(rule['terms'])} → sum {rule['sum']}, required ≥ {rule['minimum']} ({mark})"


def describe(event):
    if event["action"] == "begin":
        return f"begin at snapshot v{event['snapshot']}"
    if "read" in event:
        source = ("own pending write" if event["source"] == "own_buffer" else
                  f"v{event['version']} by {event['writer'] or 'initial store'}")
        return f"read {event['read']}={event['value']} from {source} into {event['binding']}"
    if "write" in event:
        guard = event.get("guard")
        reason = f" ({guard['register']}={guard['actual']} tested {guard['op']} {guard['literal']})" if guard else ""
        return f"{'buffer' if event['buffered'] else 'skip'} {event['write']}={event['value']}{reason}"
    if event["status"] == "committed":
        return f"commit v{event['version']} with {cells(event['writes'])} | {score(event['invariant'])}"
    cause = "requested by schedule"
    if "conflicts" in event:
        cause = ", ".join(f"{k} v{v['version']} by {v['writer']} newer than v{event['snapshot']}"
                          for k, v in event["conflicts"].items())
    return f"abort ({cause}), discard {cells(event['discarded'])}"


def report(run):
    lines = ["SNAPSHOT REPLAY", "Initial invariant   " + score(run["initial_invariant"])]
    for e in run["trace"]:
        lines.append(f"{e['step']:>3}  {e['tx']:<10} {describe(e)}")
    lines.append("\nCOMMITTED VERSIONS")
    for key, versions in run["versions"].items():
        chain = " → ".join(f"{v['value']}@v{v['version']}({v['writer'] or 'initial store'})" for v in versions)
        lines.append(f"{key}: {chain}")
    graph = run["version_order"]
    lines.append("\nVERSION ORDER")
    lines.append(f"{len(graph['compatible_serial_orders'])}/{len(run['serial'])} serial orders preserve "
                 "the observed source writers and per-key version order.")
    if graph["cycle"]:
        lines.append("A cycle of required precedences:")
        lines.extend("  " + describe_edge(edge) for edge in graph["cycle"])
    lines.append("\nSERIAL REPLAYS OF COMMITTED PROGRAMS")
    for serial in run["serial"]:
        order = " → ".join(serial["order"]) or "(empty)"
        match = serial["matches_observations"] and serial["matches_final"]
        lines.append(f"{order}: {cells(serial['final'])} | final invariant {serial['final_invariant']['holds']} | match {match}")
        lines.append("  initial   " + score(serial["initial_invariant"]))
        for commit in serial["commits"]:
            name = commit["tx"]
            calls = [f"{kind} {key}={value}" if value is not None else f"skip {key}"
                     for kind, key, value in serial["observations"][name]]
            lines.append(f"  {name}: {', '.join(calls) or '(empty program)'}")
            lines.append(f"    commit v{commit['version']} (step {commit['step']}) with "
                         f"{cells(commit['writes'])} | {score(commit['invariant'])}")
    count = len(run["matching_serial_orders"])
    lines.append(f"\n{count}/{len(run['serial'])} orders match committed read values, write decisions and final cells.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", help="scenario JSON path or - for stdin")
    parser.add_argument("--json", action="store_true", help="emit a machine-readable replay")
    args = parser.parse_args()
    try:
        if args.scenario == "-":
            case = load(sys.stdin.buffer)
        else:
            with open(args.scenario, "rb") as stream:
                case = load(stream)
        run = analyze(case)
    except (OSError, ValueError) as exc:
        print(f"scenario error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(run, ensure_ascii=True, indent=2) if args.json else report(run))
    return 0


if __name__ == "__main__":
    sys.exit(main())
