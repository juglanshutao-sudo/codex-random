"""Resolve ground constraints or verify a previously emitted dictionary tree."""
import argparse
import json
from pathlib import Path
import re
import sys

from explanation import explain
from terms import Invalid, TooLarge, NAME, Program, fields, instantiate, parse


def load(path):
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise Invalid("duplicate JSON key: " + k)
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def validate_choices(obj):
    if not isinstance(obj, dict):
        raise Invalid("choices must be a path-to-instance object")
    for key, val in obj.items():
        if (not re.fullmatch(r"root(?:\.(?:0|[1-9][0-9]*))*", key)
                or not isinstance(val, str) or not NAME.fullmatch(val)):
            raise Invalid("invalid choice path or instance id")


def limits(depth, nodes):
    if type(depth) is not int or not 0 <= depth <= 40:
        raise Invalid("depth must be an integer from 0 to 40")
    if type(nodes) is not int or not 1 <= nodes <= 2048:
        raise Invalid("nodes must be an integer from 1 to 2048")


def has_guide(choices, path):
    return path in choices or any(p.startswith(path + ".") for p in choices)


def solve(program, choices, depth=24, nodes=512):
    validate_choices(choices)
    limits(depth, nodes)
    used = set()
    visited = 0
    deferred = {}

    def defer(path, reason):
        for key in choices:
            if key == path or key.startswith(path + "."):
                deferred[key] = reason

    def visit(goal, path, ancestors, level):
        nonlocal visited
        visited += 1
        node = {"path": path, "goal": str(goal)}
        if goal in ancestors and not has_guide(choices, path):
            return dict(node, status="cycle", ancestor=ancestors[goal])
        if level > depth:
            defer(path, "depth_limit")
            return dict(node, status="depth_limit")
        matches = program.matching(goal)
        node["matches"] = sorted(matches)
        if path in choices:
            if len(matches) < 2 or choices[path] not in matches:
                raise Invalid("selection must name a matching overlapping head at " + path)
            instance = choices[path]
            used.add(path)
        elif not matches:
            return dict(node, status="missing")
        elif len(matches) > 1:
            return dict(node, status="ambiguous")
        else:
            instance = next(iter(matches))
        bindings = matches[instance]
        node.update(instance=instance, bindings={k: str(v) for k, v in sorted(bindings.items())},
                    children=[])
        for i, predicate in enumerate(program.rules[instance].needs):
            child_path = path + "." + str(i)
            if visited >= nodes:
                for j in range(i, len(program.rules[instance].needs)):
                    defer(path + "." + str(j), "node_limit")
                return dict(node, status="node_limit", pending=i)
            try:
                child_goal = instantiate(predicate, bindings)
            except TooLarge:
                for j in range(i, len(program.rules[instance].needs)):
                    defer(path + "." + str(j), "term_limit")
                return dict(node, status="term_limit", pending=i)
            child = visit(child_goal, child_path, {**ancestors, goal: path}, level + 1)
            node["children"].append(child)
        status = "proved" if all(c["status"] == "proved" for c in node["children"]) else "unsatisfied"
        return dict(node, status=status)

    tree = visit(program.goal, "root", {}, 0)
    unused = set(choices) - used - set(deferred)
    if unused:
        raise Invalid("unreached choice: " + sorted(unused)[0])
    report = {"format": "dictionary-trail/1", "policy": "guided" if choices else "strict",
            "choices": choices, "limits": {"depth": depth, "nodes": nodes}, "tree": tree}
    if deferred:
        report["deferred_choices"] = deferred
    return report


def replay(program, report):
    """Check the proof top-down using its bindings as witnesses for ground equations."""
    fields(report, {"format", "policy", "choices", "limits", "tree"})
    choices = report["choices"]
    validate_choices(choices)
    if report["format"] != "dictionary-trail/1" or report["policy"] != ("guided" if choices else "strict"):
        raise Invalid("invalid certificate format or policy")
    fields(report["limits"], {"depth", "nodes"})
    depth, nodes = report["limits"]["depth"], report["limits"]["nodes"]
    limits(depth, nodes)
    used = set()
    count = 0

    def check(node, expected, path, ancestors, level):
        nonlocal count
        count += 1
        if level > depth or count > nodes or (expected in ancestors and not has_guide(choices, path)):
            raise Invalid("proof exceeds its limits or contains a cycle at " + path)
        fields(node, {"path", "goal", "matches", "instance", "bindings", "children", "status"})
        if node["path"] != path or str(expected) != node["goal"] or node["status"] != "proved":
            raise Invalid("unproved or incorrect goal at " + path)
        matches = sorted(program.matching(expected))
        name = node["instance"]
        if node["matches"] != matches or name not in matches:
            raise Invalid("incorrect set of matching heads at " + path)
        if len(matches) > 1:
            if choices.get(path) != name:
                raise Invalid("overlap lacks explicit selection at " + path)
            used.add(path)
        rule = program.rules[name]
        fields(node["bindings"], rule.head.variables())
        bindings = {k: parse(v) for k, v in node["bindings"].items()}
        if (any(v.variables() or str(v) != node["bindings"][k] for k, v in bindings.items())
                or instantiate(rule.head, bindings) != expected):
            raise Invalid("incorrect substitution at " + path)
        children = node["children"]
        if not isinstance(children, list) or len(children) != len(rule.needs):
            raise Invalid("prerequisite count differs at " + path)
        args = [check(child, instantiate(need, bindings), path + "." + str(i), ancestors | {expected}, level + 1)
                for i, (child, need) in enumerate(zip(children, rule.needs))]
        return name + ("(" + ",".join(args) + ")" if args else "")

    dictionary = check(report["tree"], program.goal, "root", set(), 0)
    if used != set(choices):
        raise Invalid("certificate contains unused selections")
    return {"verified": True, "policy": report["policy"], "goal": str(program.goal),
            "nodes": count, "dictionary": dictionary}


def resolution_options(parser):
    parser.add_argument("program")
    parser.add_argument("--choices", help="JSON map from overlapping goal paths to chosen instance IDs")
    parser.add_argument("--select", action="append", default=[], metavar="PATH=INSTANCE",
                        help="add a path-specific selection; repeat for nested choices")
    parser.add_argument("--depth", type=int, default=24)
    parser.add_argument("--nodes", type=int, default=512)


def selections(args):
    choices = load(args.choices) if args.choices else {}
    validate_choices(choices)
    for assignment in args.select:
        path, sep, name = assignment.partition("=")
        if not sep or path in choices:
            raise Invalid("expected one unique PATH=INSTANCE per selected path")
        choices[path] = name
    validate_choices(choices)
    return choices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("solve", help="construct a proof or diagnose a failed goal")
    resolution_options(build)
    inspect = sub.add_parser("explain", help="explain rule matches, instantiations and specificities at a path")
    resolution_options(inspect)
    inspect.add_argument("--at", default="root", metavar="PATH")
    inspect.add_argument("--proof", help="explain a previously saved successful report after independent replay")
    verify = sub.add_parser("replay", help="independently verify a successful solve report")
    verify.add_argument("program")
    verify.add_argument("certificate")
    args = parser.parse_args()
    try:
        program = Program(load(args.program))
        if args.action == "replay":
            data = replay(program, load(args.certificate))
            code = 0
        elif args.action == "explain":
            verified = None
            if args.proof:
                if args.select or args.choices or args.depth != 24 or args.nodes != 512:
                    raise Invalid("--proof uses the saved choices and limits")
                report = load(args.proof)
                verified = replay(program, report)
            else:
                report = solve(program, selections(args), args.depth, args.nodes)
            print(explain(program, args.program, report, args.at, verified))
            return 0
        else:
            data = solve(program, selections(args), args.depth, args.nodes)
            code = 0 if data["tree"]["status"] == "proved" else 1
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return code
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
