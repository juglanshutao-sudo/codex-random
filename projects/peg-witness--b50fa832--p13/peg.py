"""Small scannerless PEG. All offsets count Unicode code points."""
from dataclasses import dataclass
from functools import cache
import json
import re


class GrammarError(ValueError):
    pass


class ResourceLimit(ValueError):
    pass


TOKEN = re.compile(r'\s+|\#.*|<-|[A-Za-z_][A-Za-z_0-9]*|"(?:\\.|[^"\\])*"|[/.&!()?*+]')
NAME = re.compile(r'[A-Za-z_][A-Za-z_0-9]*\Z')


@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple = ()
    value: str = ''


class RuleReader:
    def __init__(self, line, number):
        self.number = number
        self.tokens = []
        offset = 0
        while offset < len(line):
            m = TOKEN.match(line, offset)
            if not m:
                raise GrammarError(f'line {number}, column {offset+1}: invalid token or unclosed literal')
            token = m[0]
            if not token.isspace() and not token.startswith('#'):
                self.tokens.append((token, offset + 1))
            offset = m.end()
        self.tokens.append(('', len(line) + 1))
        self.i = 0

    @property
    def token(self):
        return self.tokens[self.i][0]

    def error(self, message):
        return GrammarError(f'line {self.number}, column {self.tokens[self.i][1]}: {message}')

    def take(self):
        token = self.token
        self.i += 1
        return token

    def expect(self, token):
        if self.token != token:
            raise self.error(f'expected {token!r}, got {self.token!r}')
        self.take()

    def choice(self, depth=0):
        if depth > 32:
            raise self.error('expression nesting exceeds 32')
        arms = [self.sequence(depth)]
        while self.token == '/':
            self.take()
            arms.append(self.sequence(depth))
        return arms[0] if len(arms) == 1 else Expr('choice', tuple(arms))

    def sequence(self, depth):
        items = []
        while self.token not in ('', '/', ')'):
            predicate = self.take() if self.token in ('&', '!') else None
            if self.token.startswith('"'):
                try:
                    value = json.loads(self.token)
                    value.encode('utf8')
                except (ValueError, UnicodeError) as exc:
                    raise self.error('expected a JSON string of Unicode scalar values') from exc
                self.take()
                expr = Expr('literal', value=value)
            elif NAME.fullmatch(self.token):
                expr = Expr('ref', value=self.take())
            elif self.token == '.':
                self.take()
                expr = Expr('any')
            elif self.token == '(':
                self.take()
                expr = self.choice(depth + 1)
                self.expect(')')
            else:
                raise self.error('expected a quoted literal, name, dot or parenthesized expression')
            if self.token in ('*', '+', '?'):
                expr = Expr(self.take(), (expr,))
            if predicate:
                expr = Expr(predicate, (expr,))
            items.append(expr)
        if not items:
            raise self.error('empty expression; write "" for epsilon')
        return items[0] if len(items) == 1 else Expr('seq', tuple(items))


def walk(expr):
    yield expr
    for child in expr.args:
        yield from walk(child)


def nullable(expr, names):
    """Conservative may-succeed-without-consuming approximation."""
    op = expr.op
    if op == 'ref':
        return expr.value in names
    if op == 'literal':
        return not expr.value
    if op == 'seq':
        return all(nullable(child, names) for child in expr.args)
    if op in ('choice', '+'):
        return any(nullable(child, names) for child in expr.args)
    return op in ('!', '&', '*', '?')


def initial_refs(expr, names):
    if expr.op == 'ref':
        yield expr.value
    for child in expr.args:
        yield from initial_refs(child, names)
        if expr.op == 'seq' and not nullable(child, names):
            break


class Grammar:
    def __init__(self, source):
        self.rules = {}
        if len(source) > 100_000:
            raise GrammarError('grammar exceeds 100000 code points')
        for number, line in enumerate(source.splitlines(), 1):
            reader = RuleReader(line, number)
            if not reader.token:
                continue
            if not NAME.fullmatch(reader.token):
                raise reader.error('expected a rule name')
            name = reader.take()
            if name in self.rules:
                raise reader.error(f'duplicate rule {name}')
            reader.expect('<-')
            self.rules[name] = reader.choice()
            if reader.token:
                raise reader.error('unexpected trailing token')
        if not self.rules or len(self.rules) > 128:
            raise GrammarError('provide between 1 and 128 named rules')
        self.start = next(iter(self.rules))
        for name, expr in self.rules.items():
            for node in walk(expr):
                if node.op == 'ref' and node.value not in self.rules:
                    raise GrammarError(f'{name}: undefined rule {node.value}')
        zero = set()
        while True:
            new = {name for name, expr in self.rules.items() if nullable(expr, zero)}
            if new == zero:
                break
            zero = new
        for name, expr in self.rules.items():
            for node in walk(expr):
                if node.op in ('*', '+') and nullable(node.args[0], zero):
                    raise GrammarError(f'{name}: potentially zero-progress repetition')
        graph = {name: sorted(set(initial_refs(expr, zero))) for name, expr in self.rules.items()}
        done, path = set(), []

        def visit(name):
            if name in path:
                cycle = ' -> '.join(path[path.index(name):] + [name])
                raise GrammarError(f'potential left recursion: {cycle}')
            if name not in done:
                path.append(name)
                for target in graph[name]:
                    visit(target)
                path.pop()
                done.add(name)
        for name in graph:
            visit(name)


@dataclass(frozen=True)
class Node:
    name: str
    start: int
    end: int
    children: tuple

    def data(self):
        return {'name': self.name, 'span': [self.start, self.end],
                'children': [child.data() for child in self.children]}


@dataclass(frozen=True)
class Match:
    end: int
    forest: tuple = ()
    size: int = 0


def evaluate(grammar, source, public, start=None, trace=None):
    """Memoized rule calls. Each successful result holds only visible captures."""
    start = start or grammar.start
    if start not in grammar.rules:
        raise GrammarError(f'unknown start rule {start}')
    farthest, expected = -1, set()

    def note(offset, expectation):
        nonlocal farthest, expected
        if offset > farthest:
            farthest, expected = offset, set()
        if offset == farthest:
            expected.add(expectation)

    def check_size(size):
        if size > 4096:
            raise ResourceLimit('public capture tree exceeds 4096 nodes')

    def event(message):
        if trace is not None:
            if len(trace) < 512:
                trace.append(message)
            elif len(trace) == 512:
                trace.append('… additional events omitted')

    @cache
    def call(name, pos, capture):
        event(f'enter {name} @{pos}')
        result = run(grammar.rules[name], pos, capture)
        if result is None:
            event(f'fail  {name} @{pos}')
            return None
        event(f'match {name} [{pos},{result.end})')
        if not capture or name not in public:
            return result
        check_size(result.size + 1)
        node = Node(name, pos, result.end, result.forest)
        return Match(result.end, (node,), result.size + 1)

    def run(expr, pos, capture):
        op = expr.op
        if op == 'literal':
            if source.startswith(expr.value, pos):
                return Match(pos + len(expr.value))
            shared = 0
            while pos+shared < len(source) and source[pos+shared] == expr.value[shared]:
                shared += 1
            note(pos+shared, json.dumps(expr.value[shared], ensure_ascii=False))
            return None
        if op == 'any':
            if pos < len(source):
                return Match(pos + 1)
            note(pos, '<any code point>')
            return None
        if op == 'ref':
            return call(expr.value, pos, capture)
        if op == 'choice':
            for index, child in enumerate(expr.args, 1):
                result = run(child, pos, capture)
                if result is not None:
                    event(f'choice @{pos} committed arm {index} through {result.end}')
                    return result
            return None
        if op == 'seq':
            forest, size = [], 0
            for child in expr.args:
                result = run(child, pos, capture)
                if result is None:
                    return None
                pos = result.end
                size += result.size
                check_size(size)
                forest.extend(result.forest)
            return Match(pos, tuple(forest), size)
        child = expr.args[0]
        if op in ('&', '!'):
            result = run(child, pos, False)
            if (result is not None) == (op == '&'):
                return Match(pos)
            note(pos, 'positive lookahead' if op == '&' else 'negative lookahead')
            return None
        result = run(child, pos, capture)
        if op == '?':
            return result if result is not None else Match(pos)
        if op == '+' and result is None:
            return None
        forest, size = [], 0
        while result is not None:
            if result.end <= pos:
                raise GrammarError('repetition did not advance')
            pos = result.end
            size += result.size
            check_size(size)
            forest.extend(result.forest)
            result = run(child, pos, capture)
        return Match(pos, tuple(forest), size)

    try:
        result = call(start, 0, bool(public))
        accepted = result is not None and result.end == len(source)
        state = 'full' if accepted else 'prefix' if result is not None else 'failed'
        if state == 'prefix':
            note(result.end, '<end of input>')
        return {'accepted': accepted, 'state': state,
                'consumed': [0, result.end] if result is not None else None,
                'tree': [n.data() for n in result.forest] if result is not None else [],
                'farthest_attempt': None if accepted else {'offset': farthest, 'expected': sorted(expected)}}
    except RecursionError as exc:
        raise ResourceLimit('interpreter recursion limit reached for this input') from exc
    finally:
        call.cache_clear()


def classify(old, new):
    if old['accepted'] != new['accepted']:
        return 'removed' if old['accepted'] else 'added'
    if old['accepted'] and old['tree'] != new['tree']:
        return 'tree'
    return None
