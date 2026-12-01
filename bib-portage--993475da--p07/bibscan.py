"""Scan classic BibTeX records and retain their original byte spans."""
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
import re


class FormatError(ValueError):
    pass


@dataclass(frozen=True)
class Part:
    value: str
    macro: bool = False


@dataclass
class Record:
    kind: str
    name: str
    fields: dict
    path: Path
    start: int
    end: int
    line: int
    raw: bytes

    @property
    def where(self):
        return f'{self.path}:{self.line}'


SPACE = b' \t\r\n\f'
WORD = re.compile(rb'[^\x00-\x20"#%\'(),={}]+')
KEY = re.compile(rb'[^\x00-\x20,}]+')
PAREN_KEY = re.compile(rb'[^\x00-\x20,})]+')
HEAD = re.compile(rb'@[\t\r\n ]*([A-Za-z][A-Za-z0-9_:.+-]*)[\t\r\n ]*([{(])')
ASCII_FOLD = str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')


def fold(value):
    return value.translate(ASCII_FOLD)


class Scanner:
    def __init__(self, path):
        self.path = path
        self.data = path.read_bytes()
        # UTF-8 is also the encoding of the AUX keys and JSON manifest.
        self.data.decode('utf-8')
        self.lines = [m.end() for m in re.finditer(rb'\r\n|\r|\n', self.data)]
        self.pos = 0

    def line(self, offset):
        return 1 + bisect_right(self.lines, offset)

    def fail(self, reason):
        raise FormatError(f'{self.path}:{self.line(self.pos)}: {reason}')

    def peek(self):
        return self.data[self.pos:self.pos + 1]

    def space(self):
        while self.pos < len(self.data) and self.data[self.pos] in SPACE:
            self.pos += 1

    def take(self, char):
        self.space()
        if self.peek() != char:
            self.fail(f'expected {char.decode()!r}')
        self.pos += 1

    def word(self, regex=WORD):
        self.space()
        m = regex.match(self.data, self.pos)
        if not m:
            self.fail('expected an identifier')
        self.pos = m.end()
        return m[0].decode('utf-8')

    def literal(self, opener):
        self.pos += 1
        start = self.pos
        depth = 0
        closer = ord('}') if opener == b'{' else ord('"')
        while self.pos < len(self.data):
            char = self.data[self.pos]
            if depth == 0 and char == closer:
                result = self.data[start:self.pos].decode('utf-8')
                self.pos += 1
                return result
            if char == ord('{'):
                depth += 1
            elif char == ord('}'):
                if not depth:
                    self.fail('unbalanced brace in quoted string')
                depth -= 1
            self.pos += 1
        self.fail('unterminated string literal')

    def expression(self):
        parts = []
        while True:
            self.space()
            char = self.peek()
            if char in (b'{', b'"'):
                parts.append(Part(self.literal(char)))
            else:
                word = self.word()
                parts.append(Part(word, not (word.isascii() and word.isdecimal())))
            self.space()
            if self.peek() != b'#':
                return parts
            self.pos += 1

    def records(self):
        while (head := HEAD.search(self.data, self.pos)):
            start = head.start()
            self.pos = head.end()
            kind = fold(head[1].decode())
            closer = b'}' if head[2] == b'{' else b')'
            if kind == 'comment':
                # BibTeX skips the @comment command and seeks its next @.
                # Enter the same outer scanning state immediately.
                continue
            fields = {}
            name = ''
            if kind == 'string':
                name = self.word()
                self.take(b'=')
                fields['value'] = self.expression()
            elif kind == 'preamble':
                fields['value'] = self.expression()
            else:
                name = self.word(KEY if closer == b'}' else PAREN_KEY)
                self.space()
                while self.peek() == b',':
                    self.pos += 1
                    self.space()
                    if self.peek() == closer:
                        break
                    field = fold(self.word())
                    if field in fields:
                        self.fail(f'duplicate field {field!r} in {name!r}')
                    self.take(b'=')
                    fields[field] = self.expression()
                    self.space()
            self.take(closer)
            yield Record(kind, name, fields, self.path, start, self.pos,
                         self.line(start), self.data[start:self.pos])
