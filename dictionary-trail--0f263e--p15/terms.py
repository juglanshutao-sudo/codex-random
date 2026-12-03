"""Finite first-order syntax shared by the resolver and evidence checker."""
import re
from dataclasses import dataclass

NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,47}")
TOKEN = re.compile(r"\s+|\?[A-Za-z][A-Za-z0-9_]{0,47}|[A-Za-z][A-Za-z0-9_]{0,47}|[(),]")
TERM_SIZE = 255
TERM_DEPTH = 48


class Invalid(ValueError):
    pass


class TooLarge(Invalid):
    pass


@dataclass(frozen=True)
class Term:
    name: str
    args: tuple = ()
    size: int = 1
    depth: int = 1

    def __str__(self):
        if self.args:
            return self.name + "(" + ",".join(map(str, self.args)) + ")"
        return self.name

    def variables(self):
        if self.name.startswith("?"):
            return {self.name}
        return set().union(*(a.variables() for a in self.args))


def make(name, args):
    size = 1 + sum(a.size for a in args)
    depth = 1 + max((a.depth for a in args), default=0)
    if size > TERM_SIZE or depth > TERM_DEPTH:
        raise TooLarge(f"type term exceeds {TERM_SIZE} symbols or {TERM_DEPTH} levels")
    return Term(name, tuple(args), size, depth)


def parse(source):
    if not isinstance(source, str) or not (0 < len(source) <= 16384):
        raise Invalid("expected a type expression of 1..16384 characters")
    tokens = TOKEN.findall(source)
    if "".join(tokens) != source:
        raise Invalid("invalid character in type expression")
    tokens = [t for t in tokens if not t.isspace()]
    pos = 0

    def expression(level):
        nonlocal pos
        if level > TERM_DEPTH:
            raise TooLarge("type nesting limit exceeded")
        if pos == len(tokens) or tokens[pos] in ("(", ")", ","):
            raise Invalid("expected a type symbol")
        name = tokens[pos]
        pos += 1
        args = []
        if pos < len(tokens) and tokens[pos] == "(":
            if name.startswith("?"):
                raise Invalid("variables cannot take arguments")
            pos += 1
            while True:
                args.append(expression(level + 1))
                if pos == len(tokens) or tokens[pos] not in (",", ")"):
                    raise Invalid("expected ',' or ')'")
                delimiter = tokens[pos]
                pos += 1
                if delimiter == ")":
                    break
        return make(name, args)

    result = expression(1)
    if pos != len(tokens):
        raise Invalid("unexpected trailing token")
    return result


def match(pattern, value, bindings):
    if pattern.name.startswith("?"):
        return bindings.setdefault(pattern.name, value) == value
    return (pattern.name == value.name and len(pattern.args) == len(value.args)
            and all(match(p, v, bindings) for p, v in zip(pattern.args, value.args)))


def instantiate(term, bindings):
    if term.name.startswith("?"):
        return bindings[term.name]
    return make(term.name, [instantiate(t, bindings) for t in term.args])


def fields(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise Invalid("expected object fields " + ", ".join(sorted(expected)))


@dataclass(frozen=True)
class Rule:
    name: str
    head: Term
    needs: tuple


class Program:
    def __init__(self, data):
        fields(data, {"goal", "instances"})
        self.class_arities = {}
        self.type_arities = {}
        self.goal = self.predicate(data["goal"])
        if self.goal.variables():
            raise Invalid("goal must be ground")
        if not isinstance(data["instances"], list) or len(data["instances"]) > 128:
            raise Invalid("instances must be an array with at most 128 items")
        self.rules = {}
        for item in data["instances"]:
            fields(item, {"id", "head", "requires"})
            name = item["id"]
            if not isinstance(name, str) or not NAME.fullmatch(name) or name in self.rules:
                raise Invalid("invalid or duplicate instance id")
            head = self.predicate(item["head"])
            needs = item["requires"]
            if not isinstance(needs, list) or len(needs) > 16:
                raise Invalid("requires must be an array with at most 16 items")
            needs = tuple(self.predicate(n) for n in needs)
            if any(n.variables() - head.variables() for n in needs):
                raise Invalid(f"{name}: prerequisite variable is absent from the head")
            self.rules[name] = Rule(name, head, needs)

    def predicate(self, source):
        result = parse(source)
        if result.name.startswith("?") or not result.args:
            raise Invalid("predicate requires a class and at least one type argument")

        def register(t, table):
            if not t.name.startswith("?"):
                if table.setdefault(t.name, len(t.args)) != len(t.args):
                    raise Invalid("inconsistent arity of " + t.name)
                for arg in t.args:
                    register(arg, self.type_arities)
        register(result, self.class_arities)
        return result

    def matching(self, goal):
        matches = {}
        for rule in self.rules.values():
            bindings = {}
            if match(rule.head, goal, bindings):
                matches[rule.name] = bindings
        return matches
