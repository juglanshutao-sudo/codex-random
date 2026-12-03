"""Finite positive rule language. Uppercase identifiers are variables, JSON strings constants."""
import json
import re
from collections import defaultdict
from dataclasses import dataclass

TOKEN = re.compile(r'\s*(?:(?P<string>"(?:[^"\\]|\\.)*")|(?P<word>[A-Za-z][A-Za-z0-9_]*)|(?P<op>:-|[(),.]))')
NAME = r"[a-z][a-z0-9_]*"


@dataclass(frozen=True)
class Atom:
    relation: str
    terms: tuple  # pairs (is_variable, text)


@dataclass(frozen=True)
class Rule:
    head: Atom
    body: tuple


class Program:
    def __init__(self, source):
        self.inputs, self.arity = {}, {}
        self.outputs, self.rules = [], []
        self.uses, self.defs = defaultdict(list), defaultdict(list)
        for line, raw in enumerate(source.splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            try:
                self._line(s)
            except (ValueError, IndexError) as exc:
                raise ValueError(f"rules line {line}: {exc}") from exc
        derived = set(self.defs)
        if derived & self.inputs.keys():
            raise ValueError("an input relation cannot also be a rule head")
        unknown = self.arity.keys() - (derived | self.inputs.keys())
        if unknown or not self.outputs or set(self.outputs) - derived:
            raise ValueError(f"declare inputs and at least one derived output; unknown relations {sorted(unknown)}")
        for rule in self.rules:
            if sum(a.relation in derived for a in rule.body) > 1:
                raise ValueError("at most one derived predicate per body is supported")

    def _declare(self, name, n):
        if n < 1 or self.arity.setdefault(name, n) != n:
            raise ValueError(f"inconsistent or zero arity: {name}")

    def _line(self, s):
        m = re.fullmatch(rf"input\s+({NAME})/(\d+)", s)
        if m:
            name, n = m.group(1), int(m.group(2))
            self._declare(name, n)
            self.inputs[name] = n
            return
        m = re.fullmatch(rf"output\s+({NAME})", s)
        if m:
            if m.group(1) not in self.outputs:
                self.outputs.append(m.group(1))
            return
        tokens = []
        pos = 0
        while pos < len(s):
            match = TOKEN.match(s, pos)
            if not match:
                raise ValueError(f"unexpected token at column {pos + 1}")
            tokens.append(match.group(match.lastgroup))
            pos = match.end()
        index = 0

        def take(want=None):
            nonlocal index
            if index == len(tokens):
                raise ValueError("unexpected end of rule")
            value = tokens[index]
            index += 1
            if want is not None and value != want:
                raise ValueError(f"expected {want}, got {value}")
            return value

        def atom():
            name = take()
            if not re.fullmatch(NAME, name):
                raise ValueError("expected lowercase relation name")
            take("(")
            terms = []
            while True:
                t = take()
                if t.startswith('"'):
                    terms.append((False, json.loads(t)))
                elif re.fullmatch(r"[A-Z][A-Za-z0-9_]*", t):
                    terms.append((True, t))
                else:
                    raise ValueError("use an uppercase variable or a quoted string")
                end = take()
                if end == ")":
                    break
                if end != ",":
                    raise ValueError("expected comma between terms")
            self._declare(name, len(terms))
            return Atom(name, tuple(terms))

        head = atom()
        take(":-")
        body = [atom()]
        if index < len(tokens) and tokens[index] == ",":
            take(",")
            body.append(atom())
        take(".")
        if index != len(tokens):
            raise ValueError("trailing tokens")
        bound = {v for a in body for var, v in a.terms if var}
        if any(var and v not in bound for var, v in head.terms):
            raise ValueError("unsafe variable in head")
        rule = Rule(head, tuple(body))
        self.rules.append(rule)
        self.defs[head.relation].append(rule)
        for i, a in enumerate(body):
            self.uses[a.relation].append((rule, i))
