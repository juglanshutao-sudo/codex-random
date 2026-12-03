"""Small grammar for named game worksheets. Source positions are 1-based."""
import re
from game import Limit, MAX_INTEGER

NAME = r'[^\W\d]\w*'
PATTERN = re.compile(rf'\s+|[0-9]+|{NAME}|[{{}}|*,()+\-]')
MAX_INPUT = 200000


class Invalid(Exception):
    pass


class Parser:
    def __init__(self, source, origin):
        self.origin = origin
        self.tokens = []
        if len(source) > MAX_INPUT:
            raise Limit(f'{origin} 超过 {MAX_INPUT} 字符')
        cursor = 0
        while cursor < len(source):
            match = PATTERN.match(source, cursor)
            if not match:
                raise Invalid(f'{origin} 第 {cursor+1} 列：非法字符 {source[cursor]!r}')
            if not match[0].isspace():
                self.tokens.append((match[0], cursor+1))
            cursor = match.end()
        self.tokens.append(('', len(source)+1))
        self.i = 0

    @property
    def token(self):
        return self.tokens[self.i][0]

    def error(self, expected):
        got, col = self.tokens[self.i]
        raise Invalid(f'{self.origin} 第 {col} 列：需要{expected}，实际为 {got or "行末"}')

    def take(self, token):
        if self.token != token:
            self.error(repr(token))
        self.i += 1

    def parse(self):
        result = self.expression()
        if self.token:
            self.error('表达式结束')
        return result

    def expression(self):
        node = self.atom()
        while self.token in ('+', '-'):
            op = self.token
            self.i += 1
            node = (op, node, self.atom())
        return node

    def atom(self):
        word = self.token
        if word == '-':
            self.i += 1
            return ('neg', self.atom())
        if word == '(':
            self.i += 1
            result = self.expression()
            self.take(')')
            return result
        if word == '{':
            self.i += 1
            left = self.options('|')
            right = self.options('}')
            return ('game', left, right)
        if word.isascii() and word.isdigit():
            self.i += 1
            digits = word.lstrip('0') or '0'
            if len(digits) > 3 or int(digits) > MAX_INTEGER:
                raise Limit(f'单个整数字面量绝对值上限 {MAX_INTEGER}')
            return ('int', int(digits))
        if word == '*':
            self.i += 1
            return ('star',)
        if word and re.fullmatch(NAME, word):
            self.i += 1
            return ('name', word)
        self.error('局面、名字、整数或括号')

    def options(self, stop):
        group = []
        if self.token != stop:
            group.append(self.expression())
            while self.token == ',':
                self.i += 1
                group.append(self.expression())
        self.take(stop)
        return group


class Book:
    def __init__(self, text, arena):
        self.arena = arena
        self.defs = {}
        self.cache = {}
        self.dependencies = {}
        if len(text) > MAX_INPUT:
            raise Limit(f'棋谱总长度上限 {MAX_INPUT} 字符')
        for line, raw in enumerate(text.splitlines(), 1):
            clean = raw.split('#')[0].strip()
            if not clean:
                continue
            name, sep, form = clean.partition('=')
            name = name.strip()
            if not sep or not re.fullmatch(NAME, name):
                raise Invalid(f'棋谱第 {line} 行：需要 名称 = 表达式')
            if name in self.defs:
                raise Invalid(f'棋谱第 {line} 行：重复定义 {name}')
            self.defs[name] = Parser(form, f'第 {line} 行 {name} 定义式').parse()
        # Check the entire workbook, then evaluate only the queried subgraph.
        for name, tree in self.defs.items():
            pending, refs = [tree], {}
            while pending:
                op, *parts = pending.pop()
                if op == 'name':
                    refs[parts[0]] = None
                elif op == 'game':
                    pending.extend(reversed(parts[0]+parts[1]))
                elif op in ('+', '-', 'neg'):
                    pending.extend(reversed(parts))
            self.dependencies[name] = tuple(refs)
        self.validate_graph()

    def validate_graph(self):
        completed = set()
        for start in self.defs:
            if start in completed:
                continue
            path = {start: None}
            frames = [(start, iter(self.dependencies[start]))]
            while frames:
                name, children = frames[-1]
                child = next(children, None)
                if child is None:
                    completed.add(name)
                    path.pop(name)
                    frames.pop()
                elif child not in self.defs:
                    raise Invalid('未知局面：'+' → '.join([*path, child]))
                elif child in path:
                    chain = list(path)
                    raise Invalid('循环定义：'+' → '.join(chain[chain.index(child):]+[child]))
                elif child not in completed:
                    path[child] = None
                    frames.append((child, iter(self.dependencies[child])))

    def lookup(self, name):
        if name in self.cache:
            return self.cache[name]
        if name not in self.defs:
            raise Invalid('未知局面：'+name)
        pending = [(name, False)]
        while pending:
            key, ready = pending.pop()
            if key in self.cache:
                continue
            if ready:
                self.cache[key] = self.evaluate(self.defs[key])
            else:
                pending.append((key, True))
                pending.extend((ref, False) for ref in reversed(self.dependencies[key]))
        return self.cache[name]

    def evaluate(self, ast):
        a = self.arena
        op, *args = ast
        if op == 'name':
            return self.lookup(args[0])
        if op == 'int':
            return a.integer(args[0])
        if op == 'star':
            return a.node([a.zero], [a.zero])
        if op == 'game':
            return a.node(*([self.evaluate(x) for x in group] for group in args))
        left = self.evaluate(args[0])
        if op == 'neg':
            return a.negative(left)
        right = self.evaluate(args[1])
        return a.add(left, right if op == '+' else a.negative(right))

    def read(self, source):
        return self.evaluate(Parser(source, '查询式').parse())
