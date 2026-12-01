#!/usr/bin/env python3
"""Token Mill command line. Standard output is JSON; diagnostics use standard error."""
import argparse
import json
import sys
from pathlib import Path

from mill import MAX_INPUT, Machine, MillError, Rule


def read_bytes(path, limit):
    try:
        if path == "-":
            data = sys.stdin.buffer.read(limit + 1)
        else:
            with Path(path).open("rb") as stream:
                data = stream.read(limit + 1)
    except (ValueError, OSError) as exc:
        raise MillError("io", str(exc), path=path) from exc
    if len(data) > limit:
        raise MillError("file_limit", f"File exceeds {limit} bytes", path=path)
    return data


def decode(data, codec, path):
    try:
        return data.decode(codec)
    except UnicodeDecodeError as exc:
        raise MillError("encoding", f"Expected {codec} text", path=path, offset=exc.start) from exc


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MillError("spec", "Duplicate JSON key", key=key)
        result[key] = value
    return result


def load_rules(path):
    raw = decode(read_bytes(path, 256 * 1024), "utf-8", path)
    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as exc:
        raise MillError("spec_json", str(exc), path=path) from exc
    if (not isinstance(obj, dict) or set(obj) != {"rules"}
            or not isinstance(obj["rules"], list)):
        raise MillError("spec", "Expected an object containing a rules array")
    result = []
    for index, item in enumerate(obj["rules"]):
        if (not isinstance(item, dict) or not {"name", "pattern"} <= item.keys()
                or item.keys() - {"name", "pattern", "skip"}):
            raise MillError("spec", "Expected name, pattern and optional skip", index=index)
        result.append(Rule(**item))
    return result


def ranges(codes):
    out = []
    for code in codes:
        if out and code == out[-1][1] + 1:
            out[-1][1] = code
        else:
            out.append([code, code])
    return out


def machine_table(m):
    return {
        "format": "token-mill/1", "start": 0, "dead": -1,
        "rules": [{"name": rule.name, "skip": rule.skip} for rule in m.rules],
        "classes": [ranges(group) for group in m.classes],
        "states": [{"id": i, "accepts": [m.rules[k].name for k in m.accepts[i]],
                    "next": row} for i, row in enumerate(m.transitions)]}


def compact_table(table):
    """Merge states with equal future transition and complete acceptance behavior."""
    states = table["states"]

    def partition(keys):
        ids = {}
        return [ids.setdefault(key, len(ids)) for key in keys]

    groups = partition(tuple(row["accepts"]) for row in states)
    while True:
        keys = ((groups[i], tuple(-1 if dst < 0 else groups[dst] for dst in row["next"]))
                for i, row in enumerate(states))
        refined = partition(keys)
        if refined == groups:
            break
        groups = refined
    result = []
    for i, group in enumerate(groups):
        if group == len(result):
            row = states[i]
            result.append({"id": group, "accepts": row["accepts"],
                           "next": [-1 if dst < 0 else groups[dst] for dst in row["next"]]})
    return {**table, "start": groups[table["start"]], "states": result}


def trace(m, source):
    """Audit the first token decision, including any nonaccepting lookahead."""
    state, best = 0, None
    visits = []
    for offset, char in enumerate(source):
        target = m.transitions[state][m.columns[ord(char)]]
        visits.append({"offset": offset, "byte": char, "from": state, "to": target})
        if target == -1:
            break
        state = target
        if m.accepts[state]:
            winner = m.rules[m.accepts[state][0]]
            best = {"end": offset + 1, "rule": winner.name, "skip": winner.skip,
                    "accepts": [m.rules[k].name for k in m.accepts[state]]}
            visits[-1]["accepts"] = best["accepts"]
    if best:
        best = {**best, "text": source[:best["end"]]}
    stop = "dead" if visits and visits[-1]["to"] == -1 else "eof"
    return {"visits": visits, "stopped_by": stop, "decision": best,
            "result": "match" if best else ("unmatched" if source else "end_of_input")}


def main(args=None):
    parser = argparse.ArgumentParser(description="Compile, audit and replay ASCII lexical rules")
    subs = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (("inspect", "report selectable rules and shortest collisions"),
                               ("table", "dump the executable DFA transition table"),
                               ("scan", "tokenize an entire input file"),
                               ("trace", "explain the first token decision")):
        sub = subs.add_parser(command, help=help_text)
        sub.add_argument("rules", help="ordered JSON rule file or - for stdin")
        if command in ("scan", "trace"):
            sub.add_argument("input", help="ASCII input file or - for stdin")
        if command == "table":
            sub.add_argument("--compact", action="store_true", help="merge behaviorally indistinguishable states")
        if command == "scan":
            sub.add_argument("--show-skipped", action="store_true")
    cfg = parser.parse_args(args)
    try:
        if cfg.rules == "-" and getattr(cfg, "input", None) == "-":
            raise MillError("spec", "Rules and input cannot both use stdin")
        m = Machine(load_rules(cfg.rules))
        if cfg.command == "inspect":
            result = m.inspect()
        elif cfg.command == "table":
            result = machine_table(m)
            if cfg.compact:
                result = compact_table(result)
        else:
            limit = MAX_INPUT if cfg.command == "scan" else 4096
            source = decode(read_bytes(cfg.input, limit), "ascii", cfg.input)
            if cfg.command == "scan":
                result = m.scan(source, show_skipped=cfg.show_skipped)
            else:
                result = trace(m, source)
        json.dump(result, sys.stdout, ensure_ascii=True, indent=2)
        print()
        return 0
    except MillError as exc:
        print(json.dumps({"error": exc.detail}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
