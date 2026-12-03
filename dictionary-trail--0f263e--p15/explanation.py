"""Explain one recorded constraint from a solver trace or a verified evidence tree."""
from itertools import combinations
import re
import shlex

from terms import Invalid, TooLarge, instantiate, match, parse


def locate(tree, path):
    if not re.fullmatch(r"root(?:\.(?:0|[1-9][0-9]*))*", path):
        raise Invalid("invalid goal path: " + path)
    node = tree
    for part in path.split(".")[1:]:
        index = int(part)
        if index >= len(node.get("children", [])):
            raise Invalid(f"{path} was not expanded below {node['path']} ({node['status']})")
        node = node["children"][index]
    return node


def first_conflict(pattern, goal):
    """The first constructor clash, or both sites of an inconsistent variable."""
    bindings = {}

    def visit(pat, term, position):
        if pat.name.startswith("?"):
            first, original = bindings.setdefault(pat.name, (position, term))
            if original != term:
                return f"{pat.name} = {original} at {first}, but {position} contains {term}"
        elif pat.name != term.name or len(pat.args) != len(term.args):
            return f"{position} needs {pat.name}/{len(pat.args)}, found {term.name}/{len(term.args)}"
        else:
            for index, (p, t) in enumerate(zip(pat.args, term.args)):
                conflict = visit(p, t, f"{position}.{index}")
                if conflict:
                    return conflict
        return None

    return visit(pattern, goal, "head")


def explain(program, program_path, report, path, verified=None):
    node = locate(report["tree"], path)
    goal = parse(node["goal"])
    matches = program.matching(goal)
    lines = [f"{path}  {goal}  [{node['status']}]",
             f"Policy: {report['policy']}. Argument positions and premise paths start at 0."]
    if verified:
        lines.append("Verified complete dictionary: " + verified["dictionary"])
    if "instance" in node:
        lines.append("Selected instance: " + node["instance"])
    elif node["status"] == "cycle":
        lines.append("Repeated ancestor: " + node["ancestor"])
    if "pending" in node:
        lines.append("First unexpanded prerequisite: " + str(node["pending"]))

    lines.append("Heads for class " + goal.name + ":")
    relevant = sorted((r for r in program.rules.values() if r.head.name == goal.name),
                      key=lambda r: r.name)
    if not relevant:
        lines.append("  No declarations for this class.")
    for rule in relevant:
        if rule.name not in matches:
            reason = first_conflict(rule.head, goal)
            lines.append(f"  {rule.name}: {rule.head}  rejected; {reason}")
            continue
        bindings = matches[rule.name]
        rendered = ", ".join(f"{var} = {val}" for var, val in sorted(bindings.items()))
        lines.append(f"  {rule.name}: {rule.head}  matches; " + (rendered or "no variables"))
        if not rule.needs:
            lines.append("    dictionary leaf")
        for i, premise in enumerate(rule.needs):
            try:
                grounded = str(instantiate(premise, bindings))
            except TooLarge:
                grounded = "[term_limit]"
            child_path = f"{path}.{i}"
            detail = ""
            if node.get("instance") == rule.name and i < len(node["children"]):
                child = node["children"][i]
                detail = f" [{child['status']}]"
            lines.append(f"    {child_path}: {premise} => {grounded}{detail}")

    if len(matches) > 1:
        lines.append("Head generality (strict resolution still reports overlap):")
        for a, b in combinations(sorted(matches), 2):
            ha, hb = program.rules[a].head, program.rules[b].head
            a_covers_b = match(ha, hb, {})
            b_covers_a = match(hb, ha, {})
            if a_covers_b and b_covers_a:
                relation = f"{a} and {b} are equivalent up to variable renaming"
            elif a_covers_b:
                relation = f"{b} is strictly more specific than {a}"
            elif b_covers_a:
                relation = f"{a} is strictly more specific than {b}"
            else:
                relation = f"{a} and {b} are incomparable"
            lines.append("  " + relation)
        lines.append("Reproduce a branch:")
        for name in sorted(matches):
            choices = dict(report["choices"])
            if choices.get(path) != name:
                choices = {k: v for k, v in choices.items() if not k.startswith(path + ".")}
            choices[path] = name
            argv = ["python3","trail.py","solve",str(program_path),
                    "--depth",str(report["limits"]["depth"]),"--nodes",str(report["limits"]["nodes"])]
            for k,v in sorted(choices.items()):
                argv.extend(["--select", k + "=" + v])
            lines.append("  " + shlex.join(argv))
    return "\n".join(lines)
