#!/usr/bin/env python3
"""Borrowed Atoms — nominal unification and ground witness checking."""
import argparse
import json
from pathlib import Path
import sys

from check import all_variables, failed_goals
from answers import report
from core import FORMAT as CORE_FORMAT, make_core, render_core, verify_core
from syntax import InputError, assignment, problem


def read(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def certificate_json(text):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"duplicate JSON object key {key!r}")
            result[key] = value
        return result

    def integer(token):
        if len(token.lstrip("-")) > 4300:
            raise InputError("JSON integer exceeds 4300 decimal digits")
        try:
            return int(token)
        except ValueError as exc:
            raise InputError("JSON integer exceeds the runtime conversion limit") from exc

    def invalid_constant(token):
        raise InputError(f"invalid JSON constant {token}")

    return json.loads(text, object_pairs_hook=unique_object, parse_int=integer,
                      parse_constant=invalid_constant)


def render(data, trace=False):
    lines = [data["status"].upper()]
    if data["status"] == "solved":
        lines.append("Most general substitution")
        lines.extend([f"  {v} := {t}" for v, t in data["substitution"].items()] or ["  identity"])
        lines.append("Residual freshness")
        lines.extend(["  " + s for s in data["freshness"]] or ["  none"])
        lines.append("Free parameters   " + (", ".join(data["parameters"]) or "none"))
        lines.append(f"Checked {data['verified_goals']} original constraint(s) symbolically and with this ground witness")
        lines.extend([f"  {v} := {t}" for v, t in data["witness"].items()] or ["  empty assignment"])
    elif data["status"] == "unsatisfiable":
        c = data["conflict"]
        lines.append(f"  {c['source']}  {c['goal']}  ({c['reason']})")
    elif data["status"] in {"accepted", "rejected"}:
        lines.extend(f"  {f['source']}  {f['goal']}" for f in data["failures"])
        lines.append(f"Checked {data['checked']} original constraint(s)")
    elif "message" in data:
        lines.append(data["message"])
    if trace:
        lines.append("Derivation")
        for i, row in enumerate(data["trace"], 1):
            lines.append(f"  {i:>2}  {row['source']:<18} {row['rule']:<19} {row['goal']}")
            if row.get("binding"):
                lines.append("      " + row["binding"])
            if row.get("residual"):
                lines.append("      retain " + row["residual"])
            for goal in row.get("produces", []) + row.get("recheck", []):
                lines.append("      → " + goal)
    return "\n".join(lines)


def main(args=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    s = commands.add_parser("solve", help="compute a substitution, residuals and a ground witness")
    s.add_argument("problem", help="problem file or - for stdin")
    s.add_argument("--trace", action="store_true", help="show all rule applications")
    k = commands.add_parser("core", help="isolate an irreducible conflict and witness every deletion")
    k.add_argument("problem", help="problem file or - for stdin")
    c = commands.add_parser("check", help="test a complete ground assignment against the original constraints")
    c.add_argument("problem")
    c.add_argument("assignment", help="lines of the form X := ground-term")
    v = commands.add_parser("replay", help="reconstruct and compare the entire JSON derivation")
    v.add_argument("problem")
    v.add_argument("certificate", help="JSON emitted by solve --json or core --json")
    for subparser in (s, k, c, v):
        subparser.add_argument("--json", action="store_true", help="emit a machine-readable report")
    ns = p.parse_args(args)
    try:
        other = getattr(ns, "assignment", getattr(ns, "certificate", None))
        if ns.problem == other == "-":
            raise InputError("stdin can supply only one input at a time")
        source = read(ns.problem)
        goals = problem(source)
        if ns.command == "solve":
            data = report(goals)
            code = int(data["status"] == "unsatisfiable")
        elif ns.command == "core":
            data = make_core(goals, source)
            code = int(data["status"] == "irreducible-conflict")
        elif ns.command == "check":
            env = assignment(read(ns.assignment))
            names = all_variables(goals)
            if set(env) != names:
                missing, extra = sorted(names - env.keys()), sorted(env.keys() - names)
                raise InputError(f"assignment domain mismatch: missing {missing}, extra {extra}")
            failures = failed_goals(goals, env)
            data = dict(status="rejected" if failures else "accepted", failures=failures, checked=len(goals))
            code = int(bool(failures))
        else:
            supplied = certificate_json(read(ns.certificate))
            if isinstance(supplied, dict) and supplied.get("format") == CORE_FORMAT:
                same, message = verify_core(goals, source, supplied)
            else:
                actual = report(goals)
                # Canonical JSON comparison distinguishes boolean and numeric fields.
                same = json.dumps(supplied, sort_keys=True) == json.dumps(actual, sort_keys=True)
                message = f"Reconstructed {len(actual['trace'])} steps. " + (
                    "All report fields match." if same else "Report differs from this derivation.")
            data = dict(status="verified" if same else "rejected-certificate", message=message)
            code = int(not same)
    except (OSError, UnicodeError, InputError, json.JSONDecodeError, RecursionError) as exc:
        message = "input or expanded term exceeds recursion capacity" if isinstance(exc, RecursionError) else str(exc)
        print(f"input error: {message}", file=sys.stderr)
        return 2
    if ns.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    elif ns.command == "core":
        print(render_core(data))
    else:
        print(render(data, getattr(ns, "trace", False)))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
