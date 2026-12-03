"""Compile the supported Sieve grammar into source-located branches and actions."""
from dataclasses import dataclass
import re


class InputError(ValueError):
    """An input problem suitable for the operator's diagnostic stream."""


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


LEX = re.compile(
    r'(?P<skip>[ \t\n]+|\#[^\n]*|/\*.*?\*/)|(?P<string>"(?:\\[^\n]|[^"\\\n])*")'
    r'|(?P<word>:?[a-zA-Z_][a-zA-Z_0-9]*)|(?P<punct>[;{},\[\]])',
    re.DOTALL,
)


def tokens(text, source):
    line = column = 1
    pos = 0
    if '\0' in text:
        prefix = text[:text.index('\0')]
        raise InputError(f'{source}:{prefix.count(chr(10)) + 1}:{len(prefix.rsplit(chr(10), 1)[-1]) + 1}: NUL in script')
    while pos < len(text):
        match = LEX.match(text, pos)
        if not match:
            raise InputError(f'{source}:{line}:{column}: unexpected or unterminated token {text[pos:pos+15]!r}')
        raw, kind = match.group(), match.lastgroup
        if kind == 'string':
            yield Token(kind, re.sub(r'\\(.)', r'\1', raw[1:-1]), line, column)
        elif kind != 'skip':
            yield Token(kind, raw.lower(), line, column)
        line += raw.count('\n')
        column = len(raw.rsplit('\n', 1)[1]) + 1 if '\n' in raw else column + len(raw)
        pos = match.end()
    yield Token('end', '', line, column)


@dataclass(frozen=True)
class Header:
    mode: str
    comparator: str
    names: tuple
    keys: tuple


@dataclass(frozen=True)
class Arm:
    token: Token
    test: Header | None
    body: tuple


@dataclass(frozen=True)
class Chain:
    arms: tuple


@dataclass(frozen=True)
class Action:
    token: Token
    folder: str | None


class Parser:
    def __init__(self, script, source):
        self.source = source
        self.stream = tokens(script, source)
        self.current = next(self.stream)
        self.capabilities = set()

    def error(self, token, message):
        raise InputError(f'{self.source}:{token.line}:{token.column}: {message}')

    def take(self):
        token = self.current
        self.current = next(self.stream)
        return token

    def at(self, value):
        return self.current.kind in ('word', 'punct') and self.current.value == value

    def expect(self, value):
        if not self.at(value):
            self.error(self.current, f'expected {value!r}, got {self.current.value!r}')
        return self.take()

    def string(self):
        if self.current.kind != 'string':
            self.error(self.current, 'expected a quoted string')
        return self.take().value

    def string_list(self):
        if not self.at('['):
            return (self.string(),)
        self.take()
        strings = [self.string()]
        while self.at(','):
            self.take()
            strings.append(self.string())
        self.expect(']')
        return tuple(strings)

    def parse(self):
        while self.at('require'):
            token = self.take()
            for capability in self.string_list():
                if capability not in {'fileinto', 'comparator-i;ascii-casemap', 'comparator-i;octet'}:
                    self.error(token, f'unsupported capability {capability!r}')
                self.capabilities.add(capability)
            self.expect(';')
        return self.statements(0)

    def header(self):
        self.expect('header')
        mode = comparator = None
        while self.current.kind == 'word' and self.current.value.startswith(':'):
            tag = self.take()
            if tag.value in (':is', ':contains') and mode is None:
                mode = tag.value[1:]
            elif tag.value == ':comparator' and comparator is None:
                comparator = self.string().lower()
                if comparator not in ('i;ascii-casemap', 'i;octet'):
                    self.error(tag, f'unsupported comparator {comparator!r}')
            else:
                self.error(tag, f'unsupported or duplicate header option {tag.value!r}')
        return Header(mode or 'is', comparator or 'i;ascii-casemap', self.string_list(), self.string_list())

    def arm(self, depth):
        token = self.take()
        test = None if token.value == 'else' else self.header()
        self.expect('{')
        body = self.statements(depth + 1)
        self.expect('}')
        return Arm(token, test, body)

    def statements(self, depth):
        if depth > 64:
            self.error(self.current, 'more than 64 nested conditionals')
        result = []
        while self.current.kind != 'end' and not (depth and self.at('}')):
            if self.at('if'):
                arms = [self.arm(depth)]
                while self.at('elsif'):
                    arms.append(self.arm(depth))
                if self.at('else'):
                    arms.append(self.arm(depth))
                result.append(Chain(tuple(arms)))
                continue
            token = self.current
            if self.at('require'):
                self.error(token, 'require must precede all commands at top level')
            if not any(self.at(name) for name in ('stop', 'keep', 'fileinto')):
                self.error(token, f'unsupported or misplaced command {token.value!r}')
            self.take()
            folder = None
            if token.value == 'fileinto':
                if 'fileinto' not in self.capabilities:
                    self.error(token, 'fileinto requires a preceding require "fileinto"')
                folder = self.string()
                if not folder:
                    self.error(token, 'empty mailbox name')
            self.expect(';')
            result.append(Action(token, folder))
        return tuple(result)
