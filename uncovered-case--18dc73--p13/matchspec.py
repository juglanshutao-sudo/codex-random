"""Typed finite sums and products, plus a direct first-match interpreter."""
from dataclasses import dataclass
import json
import re

IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
TUPLE = "()"


class InputError(ValueError):
    pass


class Undecided(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(string):
    return json.loads(string, object_pairs_hook=unique_object)


def exact_keys(obj, keys, where):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise InputError(f"{where}: expected keys {', '.join(keys)}")


def identifier(value, where):
    if not isinstance(value, str) or not IDENT.fullmatch(value):
        raise InputError(f"{where}: expected an ASCII identifier")
    return value


def type_ref(value, names, where):
    if isinstance(value, str) and value in names:
        return value
    if isinstance(value, list) and len(value) >= 2:
        return tuple(type_ref(item, names, f"{where}[{i}]") for i, item in enumerate(value))
    raise InputError(f"{where}: expected a declared type name or a tuple of at least two types")


@dataclass(frozen=True)
class Term:
    tag: str
    children: tuple = ()


ANY = Term("_")


def external(term):
    if term.children:
        return [term.tag, *(external(c) for c in term.children)]
    return term.tag


def variants(types, ref):
    if isinstance(ref, tuple):
        return {TUPLE: ref}
    return types[ref]


def parse_term(raw, ref, types, where, ground=False):
    if raw == "_":
        if ground:
            raise InputError(f"{where}: a replay value must be concrete")
        return ANY
    if isinstance(raw, str):
        tag, items = raw, []
    elif isinstance(raw, list) and len(raw) >= 2 and isinstance(raw[0], str):
        tag, items = raw[0], raw[1:]
    else:
        raise InputError(f"{where}: expected a tag string or [tag, child, ...]")
    table = variants(types, ref)
    if tag not in table:
        raise InputError(f"{where}: unexpected tag {tag!r}; expected {', '.join(table)}")
    fields = table[tag]
    if len(items) != len(fields):
        raise InputError(f"{where}: {tag} takes {len(fields)} fields, got {len(items)}")
    return Term(tag, tuple(parse_term(child, field, types, f"{where}[{i + 1}]", ground)
                           for i, (child, field) in enumerate(zip(items, fields))))


@dataclass
class Spec:
    types: dict
    subject: object
    arms: list


def validate_acyclic(types):
    active, done = set(), set()

    def visit(ref):
        if isinstance(ref, tuple):
            for item in ref:
                visit(item)
        elif ref in active:
            raise InputError(f"recursive type cycle reaches {ref}")
        elif ref not in done:
            active.add(ref)
            for fields in types[ref].values():
                for child in fields:
                    visit(child)
            active.remove(ref)
            done.add(ref)

    for ref in types:
        visit(ref)


def load_spec(data):
    exact_keys(data, ("types", "subject", "arms"), "document")
    definitions = data["types"]
    if not isinstance(definitions, dict) or not definitions:
        raise InputError("types: expected a nonempty object of type declarations")
    types = {}
    for name, choices in definitions.items():
        identifier(name, "type name")
        if not isinstance(choices, dict) or not choices:
            raise InputError(f"{name}: expected at least one constructor")
        table = {}
        for tag, fields in choices.items():
            identifier(tag, f"{name} constructor")
            if not isinstance(fields, list):
                raise InputError(f"{name}.{tag}: expected a list of field types")
            table[tag] = tuple(type_ref(f, definitions, f"{name}.{tag}[{i}]")
                               for i, f in enumerate(fields))
        types[name] = table
    validate_acyclic(types)
    subject = type_ref(data["subject"], types, "subject")
    if not isinstance(data["arms"], list):
        raise InputError("arms: expected an ordered list")
    arms = []
    for i, arm in enumerate(data["arms"], 1):
        where = f"arm {i}"
        exact_keys(arm, ("label", "pattern"), where)
        if not isinstance(arm["label"], str) or not arm["label"].strip():
            raise InputError(f"{where}: label must contain text")
        arms.append((arm["label"], parse_term(arm["pattern"], subject, types, where)))
    return Spec(types, subject, arms)


def matches(pattern, value):
    if pattern == ANY:
        return True
    return (pattern.tag == value.tag and len(pattern.children) == len(value.children)
            and all(matches(p, v) for p, v in zip(pattern.children, value.children)))


def first_match(arms, value):
    return next((i for i, (_, pattern) in enumerate(arms, 1) if matches(pattern, value)), None)
