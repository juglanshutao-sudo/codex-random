"""Deletion-minimal conflict extraction and independent verification of each deletion."""
from hashlib import sha256
import json

from answers import checked_witness, report
from check import all_variables, failed_goals
from syntax import Abs, Atom, InputError, VAR, assignment, show
from unify import solve


FORMAT = "borrowed-atoms/core/1"


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def line_number(goal):
    return int(goal.source[1:])


def witness_text(env):
    return {v: show(t) for v, t in sorted(env.items())}


def make_core(goals, text):
    initial = solve(goals)
    envelope = dict(format=FORMAT, source_sha256=digest(text))
    if not initial.conflict:
        _, witness = checked_witness(goals, initial)
        return dict(envelope, status="satisfiable", witness=witness_text(witness))

    # If deleting a line already made a satisfiable set, further deletions
    # preserve that witness. A single ordered pass therefore yields irreducibility.
    core = list(goals)
    witnesses = {}
    for goal in goals:
        trial = [g for g in core if g.source != goal.source]
        result = solve(trial)
        if result.conflict:
            core = trial
        else:
            _, witnesses[goal.source] = checked_witness(trial, result)

    raw = text.splitlines()
    names = all_variables(core)
    members = []
    for goal in core:
        # Restrict an earlier deletion witness to the final core vocabulary.
        # A variable exclusive to the omitted line may receive any ground value.
        env = {v: witnesses[goal.source].get(v, Abs("w", Atom("w"))) for v in names}
        if [f["source"] for f in failed_goals(core, env)] != [goal.source]:
            raise RuntimeError("ground deletion witness did not separate the omitted constraint")
        n = line_number(goal)
        members.append(dict(line=n, text=raw[n-1], witness_if_deleted=witness_text(env)))
    return dict(envelope, status="irreducible-conflict", members=members, refutation=report(core))


def decode_witness(value, names):
    if not isinstance(value, dict) or set(value) != names:
        raise InputError("witness domain differs from the expected variables")
    lines = []
    for v, t in value.items():
        if (not VAR.fullmatch(v) or not isinstance(t, str) or len(t.splitlines()) != 1
                or t.splitlines()[0] != t or "//" in t):
            raise InputError("invalid term in witness")
        lines.append(f"{v} := {t}")
    return assignment("\n".join(lines))


def verify_core(goals, text, certificate):
    """Check the supplied subset directly, without running the extractor."""
    base = {"format", "source_sha256", "status"}
    if certificate.get("source_sha256") != digest(text):
        return False, "Source fingerprint differs."
    try:
        if certificate.get("status") == "satisfiable":
            if set(certificate) != base | {"witness"}:
                return False, "Malformed satisfiable certificate."
            env = decode_witness(certificate["witness"], all_variables(goals))
            if failed_goals(goals, env):
                return False, "Ground witness violates an original constraint."
            return True, f"Ground witness satisfies all {len(goals)} constraints."
        if set(certificate) != base | {"members", "refutation"} or certificate.get("status") != "irreducible-conflict":
            return False, "Malformed conflict certificate."
        members = certificate["members"]
        if not isinstance(members, list) or not members:
            return False, "A conflict requires a nonempty ordered subset."
        originals = {line_number(g): g for g in goals}
        source_lines = text.splitlines()
        core = []
        prev = 0
        for item in members:
            if not isinstance(item, dict) or set(item) != {"line", "text", "witness_if_deleted"}:
                return False, "Malformed core member."
            n = item["line"]
            if type(n) is not int or n not in originals or n <= prev:
                return False, "Invalid, repeated or out-of-order original line number."
            if item["text"] != source_lines[n-1]:
                return False, f"L{n} differs from its original source text."
            core.append(originals[n])
            prev = n
        actual = report(core)
        if actual["status"] != "unsatisfiable":
            return False, "Selected subset is satisfiable."
        if json.dumps(certificate["refutation"], sort_keys=True) != json.dumps(actual, sort_keys=True):
            return False, "Subset refutation differs from the reconstructed derivation."
        names = all_variables(core)
        for goal, item in zip(core, members):
            env = decode_witness(item["witness_if_deleted"], names)
            failures = failed_goals(core, env)
            if [f["source"] for f in failures] != [goal.source]:
                return False, f"Deletion witness for {goal.source} does not isolate that line."
    except InputError as exc:
        return False, f"Invalid ground witness: {exc}"
    return True, f"Replayed {len(actual['trace'])} conflict steps and checked {len(core)} deletion witnesses."


def render_core(data):
    if data["status"] == "satisfiable":
        lines = ["SATISFIABLE", "Ground witness for the full input"]
        lines.extend([f"  {v} := {t}" for v, t in data["witness"].items()] or ["  empty assignment"])
        return "\n".join(lines)
    members = data["members"]
    lines = [f"IRREDUCIBLE CONFLICT  ({len(members)} constraints)"]
    for item in members:
        n = item["line"]
        env = ", ".join(f"{v} := {t}" for v, t in item["witness_if_deleted"].items())
        lines.append(f"  L{n}  {item['text']}")
        lines.append(f"      without L{n}: {env or 'empty assignment'}")
    conflict = data["refutation"]["conflict"]
    lines.append(f"Conflict at {conflict['source']}: {conflict['goal']} ({conflict['reason']})")
    return "\n".join(lines)
