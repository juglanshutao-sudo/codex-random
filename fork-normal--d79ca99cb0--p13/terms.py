"""Finite unsorted first-order terms; positions use 1-based child indices."""
from dataclasses import dataclass
import re

NAME = r'[A-Za-z_][A-Za-z_0-9]*'
TOKEN = re.compile(rf'\?{NAME}|{NAME}|[(),]')


@dataclass(frozen=True)
class Term:
    name: str
    args: tuple = ()

    @property
    def variable(self):
        return self.name.startswith('?')

    def __str__(self):
        if not self.args:
            return self.name
        return f"{self.name}({','.join(map(str, self.args))})"


@dataclass(frozen=True)
class Rule:
    name: str
    lhs: Term
    rhs: Term


def parse(source):
    tokens = []
    offset = 0
    while offset < len(source):
        if source[offset].isspace():
            offset += 1
            continue
        m = TOKEN.match(source, offset)
        if not m:
            raise ValueError(f'unexpected character at column {offset + 1}')
        tokens.append(m.group())
        offset = m.end()
    i = 0

    def term():
        nonlocal i
        if i >= len(tokens) or tokens[i] in ('(', ',', ')'):
            raise ValueError('expected a symbol or ?variable')
        name = tokens[i]
        i += 1
        args = []
        if i < len(tokens) and tokens[i] == '(':
            if name.startswith('?'):
                raise ValueError('variable cannot have arguments')
            i += 1
            args.append(term())
            while i < len(tokens) and tokens[i] == ',':
                i += 1
                args.append(term())
            if i >= len(tokens) or tokens[i] != ')':
                raise ValueError('expected closing parenthesis')
            i += 1
        return Term(name, tuple(args))

    result = term()
    if i != len(tokens):
        raise ValueError(f'unexpected token {tokens[i]!r}')
    return result


def walk(t, pos=()):
    yield pos, t
    for i, child in enumerate(t.args, 1):
        yield from walk(child, pos + (i,))


def variables(t):
    return {x.name for _, x in walk(t) if x.variable}


def read_rules(source):
    rules, names, arities = [], set(), {}
    for line_no, line in enumerate(source.splitlines(), 1):
        line = line.partition('#')[0].strip()
        if not line:
            continue
        try:
            m = re.fullmatch(rf'({NAME})\s*:\s*(.+?)\s*->\s*(.+)', line)
            if not m:
                raise ValueError('expected name: lhs -> rhs')
            name, left, right = m.groups()
            if name in names:
                raise ValueError(f'duplicate rule {name}')
            lhs, rhs = parse(left), parse(right)
            if lhs.variable:
                raise ValueError('variable at root of left side')
            extra = variables(rhs) - variables(lhs)
            if extra:
                raise ValueError(f'unbound RHS variables: {sorted(extra)}')
            for side in (lhs, rhs):
                for _, t in walk(side):
                    if not t.variable and arities.setdefault(t.name, len(t.args)) != len(t.args):
                        raise ValueError(f'inconsistent arity for {t.name}')
            names.add(name)
            rules.append(Rule(name, lhs, rhs))
        except ValueError as error:
            raise ValueError(f'line {line_no}: {error}') from error
    if not rules:
        raise ValueError('no rules')
    return rules


def instantiate(t, bindings):
    """Simultaneous substitution; variables in subjects remain rigid."""
    if t.variable:
        return bindings.get(t.name, t)
    return Term(t.name, tuple(instantiate(c, bindings) for c in t.args))


def unify(left, right):
    equations = [(left, right)]
    result = {}
    while equations:
        a, b = equations.pop()
        a, b = instantiate(a, result), instantiate(b, result)
        if a == b:
            continue
        if not a.variable and b.variable:
            a, b = b, a
        if a.variable:
            if a.name in variables(b):
                return None
            single = {a.name: b}
            result = {v: instantiate(t, single) for v, t in result.items()}
            result[a.name] = b
        elif a.name == b.name and len(a.args) == len(b.args):
            equations.extend(zip(a.args, b.args))
        else:
            return None
    return result


def match(pattern, subject):
    equations = [(pattern, subject)]
    result = {}
    while equations:
        a, b = equations.pop()
        if a.variable:
            if result.setdefault(a.name, b) != b:
                return None
        elif a.name == b.name and len(a.args) == len(b.args):
            equations.extend(zip(a.args, b.args))
        else:
            return None
    return result


def replace(t, pos, value):
    if not pos:
        return value
    i = pos[0] - 1
    if not 0 <= i < len(t.args):
        raise ValueError('position outside term')
    child = replace(t.args[i], pos[1:], value)
    return Term(t.name, t.args[:i] + (child,) + t.args[i + 1:])


def at(t, pos):
    for index in pos:
        if type(index) is not int or not 1 <= index <= len(t.args):
            raise ValueError('position outside term')
        t = t.args[index - 1]
    return t


def rename(rule, tag):
    bindings = {v: Term('?' + tag + '_' + v[1:]) for v in variables(rule.lhs)}
    return Rule(rule.name, instantiate(rule.lhs, bindings), instantiate(rule.rhs, bindings))


def overlaps(rules):
    for i, outer in enumerate(rules):
        a = rename(outer, 'A')
        for j, inner in enumerate(rules):
            b = rename(inner, 'B')
            for pos, sub in walk(a.lhs):
                if sub.variable or (not pos and i >= j):
                    continue
                subst = unify(sub, b.lhs)
                if subst is not None:
                    peak = instantiate(a.lhs, subst)
                    left = instantiate(a.rhs, subst)
                    right = instantiate(replace(a.lhs, pos, b.rhs), subst)
                    desc = dict(outer=a.name, inner=b.name, position=list(pos),
                                mgu={k: str(v) for k, v in sorted(subst.items())},
                                peak=str(peak), left=str(left), right=str(right))
                    yield desc, peak, left, right


def apply(rule, t, pos):
    bindings = match(rule.lhs, at(t, pos))
    if bindings is None:
        raise ValueError(f'{rule.name} does not match at {pos}')
    return replace(t, pos, instantiate(rule.rhs, bindings))


def successors(rules, t):
    for pos, sub in walk(t):
        if sub.variable:
            continue
        for rule in rules:
            if rule.lhs.name == sub.name:
                bindings = match(rule.lhs, sub)
                if bindings is not None:
                    yield replace(t, pos, instantiate(rule.rhs, bindings)), rule.name, pos
