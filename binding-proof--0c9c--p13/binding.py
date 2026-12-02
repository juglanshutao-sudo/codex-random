"""Binding Proof. A configurable Pratt parser and minimum grouping printer."""
import argparse
from itertools import combinations
from optimal import minimum
import json
import re
import sys
from pathlib import Path

ATOM = re.compile(r'(?:[A-Za-z_][A-Za-z0-9_]*|[0-9]+)')
OP = re.compile(r'[!#$%&*+,./:;<=>?@^|~\-]+')

class Grammar:
    def __init__(self, table):
        if not isinstance(table, dict) or set(table) != {'prefix', 'infix'}:
            raise ValueError('table must contain prefix and infix objects')
        self.prefix = {}
        self.infix = {}
        for role, entries in table.items():
            if not isinstance(entries, dict):
                raise ValueError(f'{role} must be an object')
            for op, rule in entries.items():
                if not OP.fullmatch(op):
                    raise ValueError(f'invalid punctuation operator {op!r}')
                if role == 'prefix':
                    self.prefix[op] = self.power(rule)
                else:
                    if not isinstance(rule, list) or len(rule) != 2 or rule[1] not in ('left', 'right'):
                        raise ValueError(f'{op}: expected [precedence, "left" or "right"]')
                    p = self.power(rule[0])
                    self.infix[op] = (p, p + (rule[1] == 'left'))
        self.symbols = sorted(set(self.prefix) | set(self.infix), key=lambda s: (-len(s), s))

    @staticmethod
    def power(p):
        if type(p) is not int or not 0 <= p <= 10000:
            raise ValueError('binding power must be an integer from 0 to 10000')
        return p

    def lex(self, source):
        pos = 0
        while pos < len(source):
            if source[pos].isspace():
                pos += 1
                continue
            m = ATOM.match(source, pos)
            if m:
                token = m[0]
            elif source[pos] in '()':
                token = source[pos]
            else:
                token = next((op for op in self.symbols if source.startswith(op, pos)), None)
                if token is None:
                    raise ValueError(f'unknown token at offset {pos}')
            yield token, pos
            pos += len(token)
        yield None, pos

    def parse(self, source):
        if not isinstance(source, str):
            raise ValueError('source must be a string')
        tokens = iter(self.lex(source))
        tok, pos = next(tokens)
        def take():
            nonlocal tok, pos
            previous = tok
            tok, pos = next(tokens)
            return previous

        def expr(minimum):
            if tok == '(':
                take()
                lhs = expr(0)
                if tok != ')':
                    raise ValueError(f'expected ) at offset {pos}')
                take()
            elif tok in self.prefix:
                op = take()
                lhs = (op, expr(self.prefix[op]))
            elif tok is not None and ATOM.fullmatch(tok):
                lhs = take()
            else:
                raise ValueError(f'expected operand at offset {pos}')
            while tok in self.infix and self.infix[tok][0] >= minimum:
                op = take()
                lhs = (op, lhs, expr(self.infix[op][1]))
            return lhs
        tree = expr(0)
        if tok is not None:
            raise ValueError(f'unexpected {tok!r} at offset {pos}')
        return tree

    def tree(self, raw):
        if isinstance(raw, str) and ATOM.fullmatch(raw):
            return raw
        if isinstance(raw, list) and len(raw) in (2, 3) and isinstance(raw[0], str):
            ops = self.prefix if len(raw) == 2 else self.infix
            if raw[0] in ops:
                return (raw[0], *(self.tree(child) for child in raw[1:]))
        raise ValueError(f'invalid AST node {raw!r}')


def operators(t, path=()):
    if isinstance(t, tuple):
        yield path
        for i, child in enumerate(t[1:], 1):
            yield from operators(child, path + (i,))


def render(t, groups, path=()):
    if isinstance(t, str):
        return t
    left = render(t[1], groups, path + (1,))
    if len(t) == 2:
        result = f'{t[0]} {left}'
    else:
        right = render(t[2], groups, path + (2,))
        result = f'{left} {t[0]} {right}'
    return '(' + result + ')' if path in groups else result


def exhaustive(g, t):
    paths = list(operators(t))[1:]
    if len(paths) > 13:
        raise ValueError('enumeration supports up to 14 operators')
    trials = 0
    for cost in range(len(paths) + 1):
        for group in combinations(paths, cost):
            trials += 1
            text = render(t, set(group))
            if g.parse(text) == t:
                return text, trials
    raise AssertionError('fully grouped tree failed to parse')


def witnesses(g, t, text):
    stack, pairs = [], []
    for i, char in enumerate(text):
        if char == '(':
            stack.append(i)
        elif char == ')':
            pairs.append((stack.pop(), i))
    result = []
    for i, j in sorted(pairs):
        candidate = text[:i] + text[i + 1:j] + text[j + 1:]
        changed = g.parse(candidate)
        if changed == t:
            raise AssertionError('redundant parentheses')
        result.append({'offsets': [i, j], 'without_pair': candidate, 'changed_ast': changed})
    return result


def report(payload):
    if not isinstance(payload, dict) or 'table' not in payload:
        raise ValueError('request must be an object containing table')
    g = Grammar(payload['table'])
    if ('ast' in payload) == ('source' in payload):
        raise ValueError('supply exactly one of ast or source')
    t = g.tree(payload['ast']) if 'ast' in payload else g.parse(payload['source'])
    text, states = minimum(g, t)
    parsed = g.parse(text)
    if parsed != t:
        raise AssertionError('round-trip mismatch')
    proof = witnesses(g, t, text)
    return {'expression': text, 'minimum_pairs': len(proof), 'ast': t, 'reparsed': parsed,
            'round_trip': True, 'witnesses': proof, 'optimization_states': states}


def unique_object(entries):
    result = {}
    for name, value in entries:
        if name in result:
            raise ValueError(f'duplicate JSON key {name!r}')
        result[name] = value
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file', help='JSON request path or - for stdin')
    arg = ap.parse_args()
    try:
        text = sys.stdin.read() if arg.file == '-' else Path(arg.file).read_text(encoding='utf-8')
        print(json.dumps(report(json.loads(text, object_pairs_hook=unique_object)), indent=2))
    except (KeyError, ValueError, TypeError, OSError, RecursionError) as exc:
        ap.exit(2, f'binding: {exc}\n')

if __name__ == '__main__':
    main()
