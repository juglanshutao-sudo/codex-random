"""A deliberately strict, source-located subset of Moodle 4.5 GIFT."""
from bisect import bisect_right
from dataclasses import dataclass
from decimal import Decimal
from html import unescape
import re


class BankError(ValueError):
    pass


@dataclass(frozen=True)
class Choice:
    label: str
    score: Decimal
    feedback: str


@dataclass(frozen=True)
class Question:
    line: int
    title: str
    prompt: str
    kind: str
    choices: tuple[Choice, ...]
    feedback: str


# Escaped characters are consumed before delimiters, so \# and \{ stay literal.
TOKEN = re.compile(r'\\[\s\S]|####|::|[{}=~#]')
ESCAPES = {char: char for char in '{}=#~:\\'}
ESCAPES['n'] = '\n'
WEIGHT = re.compile(r'%(-?[0-9]{1,3}(?:\.[0-9]{1,7})?)%')
MARKUP = re.compile(r'<[/!?a-zA-Z][^>]*>|@@PLUGINFILE@@')


class Reader:
    def __init__(self, source):
        self.source = source
        self.starts = [0, *(m.end() for m in re.finditer('\n', source))]

    def position(self, pos):
        line = bisect_right(self.starts, pos)
        return line, pos - self.starts[line - 1] + 1

    def fail(self, pos, message):
        line, col = self.position(pos)
        raise BankError(f'line {line}, column {col}: {message}')

    def literal(self, lo, hi, default='moodle', *, title=False):
        raw = self.source[lo:hi]
        pos = lo + len(raw) - len(raw.lstrip())
        raw = raw.strip()
        fmt = default
        if not title:
            match = re.match(r'^\[([a-zA-Z]+)\]', raw)
            if match:
                fmt = match[1].lower()
                if fmt not in {'html', 'plain', 'moodle'}:
                    self.fail(pos, f'unsupported text format [{match[1]}]')
                remainder = raw[match.end():]
                pos += match.end() + len(remainder) - len(remainder.lstrip())
                raw = remainder.strip()
        def decode(m):
            if m[1] not in ESCAPES:
                self.fail(pos + m.start(), f'unsupported escape {m[0]!r}')
            return ESCAPES[m[1]]
        value = re.sub(r'\\(.|$)', decode, raw)
        if not title and fmt != 'plain' and MARKUP.search(value):
            self.fail(pos, 'rich markup or embedded files need manual conversion')
        if not title and fmt == 'html':
            # In HTML character data, physical whitespace collapses before
            # character references are interpreted (e.g. a nonbreaking space).
            value = unescape(re.sub(r'[ \t\r\n\f]+', ' ', value))
        if not title and fmt == 'moodle' and re.search(r'&(?:#\w+|[a-zA-Z]+);', value):
            self.fail(pos, 'ambiguous entity in Moodle-formatted text; choose [html] or [plain]')
        return value, fmt

    def question(self, lo, hi):
        s = self.source
        lo += len(s[lo:hi]) - len(s[lo:hi].lstrip())
        tokens = [m for m in TOKEN.finditer(s, lo, hi) if not m[0].startswith('\\')]
        title = ''
        start = lo
        if s.startswith('$CATEGORY:', lo):
            self.fail(lo, 'category directive is outside the choice-bank profile')
        if s.startswith('::', lo):
            end = next((m for m in tokens[1:] if m[0] == '::'), None)
            if end is None:
                self.fail(lo, 'unterminated title')
            title = self.literal(lo + 2, end.start(), title=True)[0]
            start = end.end()
        braces = [m for m in tokens if m.start() >= start and m[0] in {'{', '}'}]
        if not braces:
            self.fail(start, 'description or missing answer block')
        if [m[0] for m in braces] != ['{', '}']:
            offending = braces[min(1, len(braces)-1)]
            self.fail(offending.start(), 'expected one balanced answer block')
        opening, closing = braces
        if s[closing.end():hi].strip():
            self.fail(closing.end(), 'text after answers (missing-word form) is unsupported')
        prompt, fmt = self.literal(start, opening.start())
        if not prompt:
            self.fail(start, 'empty question prompt')
        begin, end = opening.end(), closing.start()
        body = [m for m in tokens if begin <= m.start() < end]
        general = [m for m in body if m[0] == '####']
        feedback = ''
        if general:
            if len(general) > 1:
                self.fail(general[1].start(), 'duplicate general feedback')
            feedback = self.literal(general[0].end(), end, fmt)[0]
            end = general[0].start()
            body = [m for m in body if m.start() < end]
        raw = s[begin:end].strip()
        if not raw:
            self.fail(begin, 'essay or empty answer block')
        if raw.startswith('#'):
            self.fail(begin, 'numerical questions are unsupported')
        separators = [m for m in body if m[0] in {'=', '~'}]
        hashes = [m for m in body if m[0] == '#']
        head = s[begin:hashes[0].start() if hashes else end].strip()
        if head in {'TRUE', 'T', 'FALSE', 'F'} and not separators:
            if len(hashes) > 2:
                self.fail(hashes[2].start(), 'extra true/false feedback delimiter')
            parts = [self.literal(m.end(), hashes[i+1].start() if i+1 < len(hashes) else end, fmt)[0]
                     for i, m in enumerate(hashes)]
            wrong, right = (parts + ['', ''])[:2]
            truth = head in {'TRUE', 'T'}
            choices = tuple(Choice(label, Decimal(correct), right if correct else wrong)
                            for label, correct in [('True', truth), ('False', not truth)])
            kind = 'true/false'
        else:
            if not any(m[0] == '~' for m in separators):
                self.fail(begin, 'matching or short-answer questions are unsupported')
            if s[begin:separators[0].start()].strip():
                self.fail(begin, 'expected = or ~ before first option')
            choices = []
            kind = 'single' if any(m[0] == '=' for m in separators) else 'multiple'
            for i, sep in enumerate(separators):
                stop = separators[i+1].start() if i+1 < len(separators) else end
                comments = [m for m in hashes if sep.end() <= m.start() < stop]
                if len(comments) > 1:
                    self.fail(comments[1].start(), 'escape a literal # in option feedback')
                limit = comments[0].start() if comments else stop
                pos = sep.end()
                pos += len(s[pos:limit]) - len(s[pos:limit].lstrip())
                score = Decimal(int(sep[0] == '='))
                if s.startswith('%', pos):
                    weight = WEIGHT.match(s, pos, limit)
                    if not weight or sep[0] != '~':
                        self.fail(pos, 'expected a ~%weight% option with at most seven decimal places')
                    score = Decimal(weight[1]) / 100
                    if abs(score) > 1:
                        self.fail(pos, 'percentage must be within -100 to 100')
                    pos = weight.end()
                label = self.literal(pos, limit, fmt)[0]
                if not label:
                    self.fail(pos, 'empty option')
                fb = self.literal(comments[0].end(), stop, fmt)[0] if comments else ''
                choices.append(Choice(label, score, fb))
            if len(choices) < 2:
                self.fail(begin, 'at least two options are required')
            if kind == 'single' and sum(c.score == 1 for c in choices) != 1:
                self.fail(begin, 'single-response profile requires one full-credit option')
            if kind == 'multiple':
                if len(choices) > 12:
                    self.fail(begin, 'multiple-response audit supports up to 12 options')
                if sum(c.score for c in choices if c.score > 0) != 1:
                    self.fail(begin, 'positive percentages must total exactly 100')
        return Question(self.position(lo)[0], title or prompt.splitlines()[0], prompt,
                        kind, tuple(choices), feedback)


def parse(source):
    source = source.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    source = re.sub(r'(?m)^[^\S\n]*//[^\n]*', lambda m: ' ' * len(m[0]), source)
    # Comments count as whitespace inside a question, yet only physical blank
    # lines divide questions. Recover boundaries before removing comments.
    reader = Reader(source)
    bad = re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', source)
    if bad:
        reader.fail(bad.start(), 'character is forbidden in XML 1.0')
    return reader


def read_bank(raw):
    raw = raw.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    reader = parse(raw)
    starts = [0]
    ends = []
    for delim in re.finditer(r'(?m)^[ \t]*\n', raw):
        ends.append(delim.start())
        starts.append(delim.end())
    ends.append(len(raw))
    result = [reader.question(a, b) for a, b in zip(starts, ends)
              if reader.source[a:b].strip()]
    if not result:
        reader.fail(0, 'empty question bank')
    return result
