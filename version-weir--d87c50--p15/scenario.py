"""Read the deliberately small JSON transaction language."""

import json
import re

from weir import COMPARE


class CaseError(ValueError):
    """A problem the author can correct in the scenario."""


def need(ok, message):
    if not ok:
        raise CaseError(message)


def fields(value, required, where, optional=()):
    need(isinstance(value, dict), f"{where}: expected an object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    need(not missing and not extra,
         f"{where}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def identifier(value, where):
    need(isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,47}", value),
         f"{where}: expected a 1–48 character ASCII identifier")


def integer(value, where):
    need(type(value) is int and -(2**63) <= value < 2**63,
         f"{where}: expected a signed 64-bit integer")


def cited(value, known, where):
    identifier(value, where)
    need(value in known, f"{where}: unknown name {value!r}")


def check_program(name, program, keys):
    need(isinstance(program, list) and len(program) <= 32,
         f"transactions.{name}: expected a list of up to 32 instructions")
    bindings = set()
    for i, op in enumerate(program, 1):
        at = f"transactions.{name} instruction {i}"
        need(isinstance(op, dict), f"{at}: expected an instruction object")
        if "read" in op:
            fields(op, {"read", "as"}, at)
            cited(op["read"], keys, at + ".read")
            identifier(op["as"], at + ".as")
            bindings.add(op["as"])
        else:
            fields(op, {"write"}, at, {"value", "from", "when"})
            cited(op["write"], keys, at + ".write")
            need(("value" in op) != ("from" in op), f"{at}: specify exactly one of value or from")
            if "value" in op:
                integer(op["value"], at + ".value")
            else:
                cited(op["from"], bindings, at + ".from")
            if "when" in op:
                guard = op["when"]
                need(isinstance(guard, list) and len(guard) == 3, f"{at}.when: expected [register, comparator, integer]")
                cited(guard[0], bindings, at + ".when")
                need(isinstance(guard[1], str) and guard[1] in COMPARE, f"{at}.when: unknown comparator")
                integer(guard[2], at + ".when")


def validate(case):
    fields(case, {"initial", "transactions", "schedule", "invariant"}, "scenario")
    keys = case["initial"]
    need(isinstance(keys, dict) and 1 <= len(keys) <= 32, "initial: expected 1–32 integer cells")
    for key, value in keys.items():
        identifier(key, "initial")
        integer(value, "initial." + key)
    programs = case["transactions"]
    need(isinstance(programs, dict) and 1 <= len(programs) <= 5, "transactions: expected 1–5 programs")
    for name, program in programs.items():
        identifier(name, "transactions")
        check_program(name, program, keys)

    rule = case["invariant"]
    fields(rule, {"sum", "at_least"}, "invariant")
    terms = rule["sum"]
    need(isinstance(terms, list) and terms, "invariant.sum: expected nonempty key list")
    for term in terms:
        cited(term, keys, "invariant.sum")
    need(len(set(terms)) == len(terms), "invariant.sum: duplicate key")
    integer(rule["at_least"], "invariant.at_least")

    schedule = case["schedule"]
    need(isinstance(schedule, list) and len(schedule) <= 170, "schedule: expected up to 170 events")
    progress, done = {}, set()
    for step, entry in enumerate(schedule, 1):
        at = f"schedule event {step}"
        need(isinstance(entry, list) and len(entry) == 2, f"{at}: expected [transaction, action]")
        name, action = entry
        cited(name, programs, at)
        need(name not in done, f"{at}: {name} already finished")
        need(action in ("begin", "next", "commit", "abort"), f"{at}: unknown action")
        if action == "begin":
            need(name not in progress, f"{at}: {name} already began")
            progress[name] = 0
            continue
        need(name in progress, f"{at}: {name} has not begun")
        if action == "next":
            need(progress[name] < len(programs[name]), f"{at}: {name} exhausted its instructions")
            progress[name] += 1
        else:
            need(action == "abort" or progress[name] == len(programs[name]),
                 f"{at}: {name} must finish its instructions before commit")
            done.add(name)
    need(done == programs.keys(), f"schedule: unfinished transactions {sorted(programs.keys() - done)}")
    return case


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        need(key not in obj, f"duplicate JSON member {key!r}")
        obj[key] = value
    return obj


def load(stream):
    raw = stream.read(65537)
    need(len(raw) <= 65536, "scenario exceeds 65536 bytes")
    try:
        case = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    except (UnicodeDecodeError, RecursionError) as exc:
        raise CaseError("expected UTF-8 JSON within the nesting limit") from exc
    return validate(case)
