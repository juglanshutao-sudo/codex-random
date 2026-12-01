"""Streaming mainline PGN reader for clock annotations. SAN is checked lexically."""
from dataclasses import dataclass, field
import re


class PgnError(ValueError):
    pass


HEADER = re.compile(r'\[\s*([A-Za-z0-9_]+)\s+"((?:[^"\\]|\\["\\])*)"\s*\]')
NUMBER = re.compile(r'(\d+)\.(\.\.)?')
WORD = re.compile(r'[^\s{}();\[\]$]+')
NAG = re.compile(r'\$[0-9]+')
SAN = re.compile(r'(?:O-O(?:-O)?|0-0(?:-0)?|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|(?:[a-h]x)?[a-h][1-8](?:=[QRBN])?)[+#]?[!?]{0,2}')
RESULTS = {'1-0', '0-1', '1/2-1/2', '*'}
COMMAND = re.compile(r'\[%(clk|emt)\b([^\]\[]*)(\]|(?=\[)|$)')
DURATION = re.compile(r'(\d{1,9}):([0-5]\d):([0-5]\d)(?:\.(\d{1,6}))?')
US = 1_000_000


@dataclass
class Move:
    number: int
    side: str
    san: str
    line: int
    readings: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)


@dataclass
class Game:
    headers: dict = field(default_factory=dict)
    moves: list = field(default_factory=list)


def tokens(stream):
    parts = None
    start = 0
    for line_no, raw_line in enumerate(stream, 1):
        line = raw_line.lstrip('\ufeff') if line_no == 1 else raw_line
        if line.startswith('%'):
            continue
        i = 0
        while i < len(line):
            if parts is not None:
                j = line.find('}', i)
                if j < 0:
                    parts.append(line[i:])
                    break
                parts.append(line[i:j])
                yield 'comment', ''.join(parts), start
                i, parts = j + 1, None
            elif line[i].isspace():
                i += 1
            elif line[i] == '{':
                start, parts = line_no, []
                i += 1
            elif line[i] == ';':
                yield 'comment', line[i + 1:], line_no
                break
            elif line[i] in '()':
                yield line[i], '', line_no
                i += 1
            else:
                if line[i] == '[':
                    kind, match = 'header', HEADER.match(line, i)
                elif line[i] == '$':
                    kind, match = 'nag', NAG.match(line, i)
                else:
                    kind, match = 'number', NUMBER.match(line, i)
                    if match is None:
                        kind, match = 'word', WORD.match(line, i)
                if match is None:
                    raise PgnError(f'line {line_no}: unexpected token near {line[i:i+32]!r}')
                yield kind, match, line_no
                i = match.end()
    if parts is not None:
        raise PgnError(f'line {start}: unclosed comment')


def annotate(move, comment, line):
    for match in COMMAND.finditer(comment):
        name, raw, close = match.groups()
        stamp = DURATION.fullmatch(raw.strip()) if close else None
        if stamp is None:
            move.issues.append({'code': 'invalid_' + name, 'line': line, 'raw': raw.strip()})
            continue
        h, m, s, frac = stamp.groups()
        value = (int(h) * 3600 + int(m) * 60 + int(s)) * US + int((frac or '').ljust(6, '0'))
        values = move.readings.setdefault(name, set())
        if values and value not in values:
            move.issues.append({'code': 'conflicting_' + name, 'line': line})
        values.add(value)


def start_position(headers, line):
    fen = headers.get('FEN')
    if fen is None:
        if headers.get('SetUp') == '1':
            raise PgnError(f'line {line}: SetUp 1 requires FEN')
        return 1, 'white'
    fields = fen.split()
    if len(fields) != 6 or fields[1] not in ('w', 'b') or not re.fullmatch('[1-9][0-9]{0,8}', fields[5]):
        raise PgnError(f'line {line}: invalid FEN active color or fullmove number')
    return int(fields[5]), 'white' if fields[1] == 'w' else 'black'


def read_games(stream):
    game = Game()
    depth = 0
    number, side = 1, 'white'
    for kind, value, line in tokens(stream):
        if kind == '(':
            depth += 1
            continue
        if kind == ')':
            if not depth:
                raise PgnError(f'line {line}: unmatched variation end')
            depth -= 1
            continue
        if depth:
            continue
        if kind == 'header':
            if game.moves:
                yield game
                game = Game()
            key, raw = value.groups()
            if key in game.headers:
                raise PgnError(f'line {line}: duplicate header {key}')
            game.headers[key] = re.sub(r'\\(["\\])', r'\1', raw)
        elif kind == 'comment':
            if game.moves:
                annotate(game.moves[-1], value, line)
        elif kind == 'nag':
            continue
        else:
            if not game.moves:
                number, side = start_position(game.headers, line)
            token = value.group()
            if kind == 'number':
                if int(value[1]) != number or bool(value[2]) != (side == 'black'):
                    raise PgnError(f'line {line}: unexpected move number {token} for {number} {side}')
            elif token in RESULTS:
                yield game
                game = Game()
            elif token in ('!', '?', '!!', '??', '!?', '?!', 'e.p.'):
                continue
            elif SAN.fullmatch(token) is not None:
                game.moves.append(Move(number, side, token, line))
                if side == 'black':
                    number += 1
                side = 'black' if side == 'white' else 'white'
            else:
                raise PgnError(f'line {line}: unrecognized movetext {token!r}')
    if depth:
        raise PgnError('EOF: unclosed variation')
    if game.moves or game.headers:
        yield game
