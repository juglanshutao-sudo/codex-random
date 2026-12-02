"""Ground equation worksheets; node numbers are assigned children-first."""
from dataclasses import dataclass, field
import re

TOKEN = re.compile(r'[A-Za-z_][A-Za-z_0-9]*|[(),=]|\s+')

@dataclass
class Problem:
    nodes: list = field(default_factory=list)
    givens: list = field(default_factory=list)
    queries: list = field(default_factory=list)
    _ids: dict = field(default_factory=dict)
    _arities: dict = field(default_factory=dict)

    def intern(self, symbol, children):
        arity = self._arities.setdefault(symbol, len(children))
        if arity != len(children):
            raise ValueError(f"{symbol} expects {arity} argument(s)")
        key = (symbol, tuple(children))
        if key not in self._ids:
            self._ids[key] = len(self.nodes)
            self.nodes.append(key)
        return self._ids[key]

    def term(self, tokens):
        # Stack of applications with their completed arguments.
        stack = []
        i = 0
        while True:
            if i >= len(tokens) or tokens[i][0] in '(),=':
                raise ValueError("expected a symbol")
            symbol = tokens[i]
            i += 1
            if i < len(tokens) and tokens[i] == '(':
                i += 1
                if i >= len(tokens) or tokens[i] != ')':
                    stack.append((symbol, []))
                    continue
                i += 1
            node = self.intern(symbol, ())
            while stack:
                func, args = stack[-1]
                args.append(node)
                if i < len(tokens) and tokens[i] == ',':
                    i += 1
                    break
                if i == len(tokens) or tokens[i] != ')':
                    raise ValueError("expected comma or closing parenthesis")
                stack.pop()
                i += 1
                node = self.intern(func, args)
            else:
                if i != len(tokens):
                    raise ValueError("unexpected trailing token")
                return node

    def names(self):
        names = []
        for symbol, args in self.nodes:
            names.append(symbol + ('(' + ', '.join(names[a] for a in args) + ')' if args else ''))
        return names


def tokenize(text):
    tokens = TOKEN.findall(text)
    if ''.join(tokens) != text:
        raise ValueError("invalid character")
    return [t for t in tokens if not t.isspace()]


def parse(text):
    p = Problem()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.partition('#')[0].strip()
        if not line:
            continue
        dest = p.queries if line.startswith('?') else p.givens
        if dest is p.queries:
            line = line[1:]
        try:
            tokens = tokenize(line)
            if tokens.count('=') != 1:
                raise ValueError("expected one equality")
            pos = tokens.index('=')
            dest.append((p.term(tokens[:pos]), p.term(tokens[pos+1:])))
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from None
    if not p.queries:
        raise ValueError("supply at least one ? query")
    return p
