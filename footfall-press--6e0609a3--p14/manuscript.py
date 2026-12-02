"""Read and validate the author's bounded JSON manuscript."""
import hashlib
import json
import re
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, required, optional=()):
    require(isinstance(value, dict), "expected a JSON object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    require(not missing and not extra, f"missing keys {sorted(missing)}, unknown keys {sorted(extra)}")


def read(path):
    def unique(pairs):
        out = {}
        for name, value in pairs:
            require(name not in out, f"duplicate JSON key {name!r}")
            out[name] = value
        return out
    def invalid(value):
        raise ValueError(f"invalid JSON constant {value}")
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(source):
    return hashlib.sha256(canonical(source).encode("utf-8")).hexdigest()


def valid_name(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", name)


def single_line(value, max_size):
    return (isinstance(value, str) and 0 < len(value) <= max_size and
            value == value.strip() and value.isprintable())


def options(value, cap, where):
    require(isinstance(value, list) and 1 <= len(value) <= cap,
            f"{where} requires 1..{cap} entries")


def weight(entry, where):
    value = entry["weight"]
    require(type(value) is int and 1 <= value <= 1000, f"{where} needs integer weight 1..1000")


def stress(value):
    return isinstance(value, str) and re.fullmatch(r"[01]{1,24}", value)


def validate(source):
    keys(source, ("title", "grammar", "lexicon", "form"))
    require(single_line(source["title"], 120), "title must be a single printable line")
    rules, banks = source["grammar"], source["lexicon"]
    require(isinstance(rules, dict) and len(rules) <= 12, "grammar allows at most 12 named rules")
    require(isinstance(banks, dict) and 1 <= len(banks) <= 64, "lexicon needs 1..64 banks")
    require(not rules.keys() & banks.keys(), "rule and bank names overlap")
    symbols = rules.keys() | banks.keys()
    require(all(valid_name(name) for name in symbols), "invalid symbol name")
    families = set()
    for name, entries in banks.items():
        options(entries, 64, name)
        for entry in entries:
            keys(entry, ("text", "stress", "weight"), ("rhyme",))
            weight(entry, name)
            require(single_line(entry["text"], 120), f"{name} needs printable word or phrase")
            require(stress(entry["stress"]), f"{name} stress must have 1..24 binary digits")
            if "rhyme" in entry:
                require(valid_name(entry["rhyme"]), f"{name} has invalid rhyme family")
                families.add(entry["rhyme"])
    require(len(families) <= 12, "at most 12 rhyme families per manuscript")
    for name, productions in rules.items():
        options(productions, 32, name)
        for production in productions:
            keys(production, ("symbols", "weight"))
            weight(production, name)
            seq = production["symbols"]
            options(seq, 8, name)
            require(all(valid_name(s) and s in symbols for s in seq), f"{name} has unknown symbol")

    visited = set()
    def walk(name, path):
        if name in banks or name in visited:
            return
        require(name not in path, "grammar cycle: " + " -> ".join(path + [name]))
        for production in rules[name]:
            for child in production["symbols"]:
                walk(child, path + [name])
        visited.add(name)
    for name in rules:
        walk(name, [])

    form = source["form"]
    keys(form, ("scheme", "lines"))
    options(form["lines"], 12, "form.lines")
    scheme = form["scheme"]
    require(isinstance(scheme, str) and re.fullmatch(r"[A-Z]+", scheme) and
            len(scheme) == len(form["lines"]), "one uppercase scheme letter per line required")
    require(len(set(scheme)) <= 8, "at most eight distinct scheme letters")
    for i, line in enumerate(form["lines"], 1):
        keys(line, ("root", "meter"))
        require(valid_name(line["root"]) and line["root"] in symbols, f"line {i} has unknown root")
        require(stress(line["meter"]), f"line {i} meter must have 1..24 binary digits")
    return sorted(families)
