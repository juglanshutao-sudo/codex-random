"""Data tokens in Praat long, short and mixed text TextGrids."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import re


class GridError(ValueError):
    pass


@dataclass(frozen=True)
class Interval:
    start: Fraction
    end: Fraction
    label: str


@dataclass(frozen=True)
class Tier:
    kind: str
    name: str
    start: Fraction
    end: Fraction
    items: tuple


@dataclass(frozen=True)
class Grid:
    start: Fraction
    end: Fraction
    tiers: tuple

    def select(self, name):
        found = [t for t in self.tiers if t.name == name]
        if len(found) != 1:
            names = ', '.join(repr(t.name) for t in self.tiers)
            raise GridError(f'需要唯一的层 {name!r}；找到 {len(found)} 个。可用层 {names}')
        if found[0].kind != 'IntervalTier':
            raise GridError(f'{name!r} 是点层，需要 IntervalTier')
        return found[0]


def decimal_text(value):
    value = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = max(30, len(str(abs(value.numerator))) + len(str(value.denominator)) + 2)
        s = format(Decimal(value.numerator) / Decimal(value.denominator), 'f')
    return s.rstrip('0').rstrip('.') if '.' in s else s


# Match non-data words too so their numeric substrings never become fields.
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z', re.ASCII)
LEX = re.compile(r'\s+|![^\n]*|"(?:""|[^"])*"(?=\s|$)|[^\s!]+')
def tokens(source):
    for match in LEX.finditer(source):
        word = match[0]
        if word.isspace() or word.startswith('!'):
            continue
        if word.startswith('"'):
            if not word.endswith('"') or len(word) < 2:
                raise GridError(f'字符串缺少完整引号，字符位置 {match.start()}')
            yield 's', word[1:-1].replace('""', '"')
        elif word in ('<exists>', '<absent>'):
            yield 'flag', word
        elif NUMBER.fullmatch(word):
            yield 'n', word


def number(text):
    if len(text) > 128 or not NUMBER.fullmatch(text):
        raise GridError(f'无效数字 {text!r}')
    d = Decimal(text)
    if abs(d.as_tuple().exponent) > 100 or d.adjusted() > 100:
        raise GridError('时间数值超过可处理精度')
    return Fraction(d)


def read_grid(path):
    path = Path(path)
    raw = path.read_bytes()
    encoding = 'utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
    try:
        return parse_grid(raw.decode(encoding).replace('\r\n','\n').replace('\r','\n'))
    except (UnicodeError, GridError) as error:
        raise GridError(f'{path.name} — {error}') from error


def parse_grid(source):
    stream = iter(tokens(source))
    def take(kind):
        item = next(stream, None)
        if item is None or item[0] != kind:
            raise GridError(f'预期字段 {kind}，读到 {item}')
        return item[1]
    def time():
        return number(take('n'))
    def count():
        s = take('n')
        if not s.isascii() or not s.isdigit() or len(s) > 8:
            raise GridError(f'无效计数 {s!r}')
        return int(s)

    if take('s') not in ('ooTextFile','ooTextFile short') or take('s') != 'TextGrid':
        raise GridError('需要 Praat 文本格式 TextGrid')
    start, end = time(), time()
    if start >= end:
        raise GridError('时间域必须为正长度')
    flag = take('flag')
    tiers = []
    for _ in range(count() if flag == '<exists>' else 0):
        kind, name = take('s'), take('s')
        lo, hi, size = time(), time(), count()
        if lo >= hi:
            raise GridError(f'{name!r} 层的时间域无效')
        items = []
        previous = lo
        if kind == 'IntervalTier':
            for k in range(size):
                a, b, label = time(), time(), take('s')
                if a != previous or a >= b:
                    raise GridError(f'{name!r} 第 {k+1} 段不连续或时长非正')
                items.append(Interval(a,b,label))
                previous = b
            if not items or previous != hi:
                raise GridError(f'{name!r} 未覆盖该层的整个时间域')
        elif kind == 'TextTier':
            for k in range(size):
                pos, mark = time(), take('s')
                if not lo <= pos <= hi or (k and pos <= previous):
                    raise GridError(f'{name!r} 第 {k+1} 个点越界或顺序冲突')
                items.append((pos, mark))
                previous = pos
        else:
            raise GridError(f'未知层类型 {kind!r}')
        tiers.append(Tier(kind,name,lo,hi,tuple(items)))
    if next(stream, None) is not None:
        raise GridError('末尾存在多余数据')
    return Grid(start,end,tuple(tiers))


def quoted(s):
    return '"' + s.replace('"','""') + '"'


def write_grid(grid, path):
    lines = ['File type = "ooTextFile"', 'Object class = "TextGrid"', '',
             decimal_text(grid.start), decimal_text(grid.end), '<exists>', str(len(grid.tiers))]
    for tier in grid.tiers:
        lines += [quoted(tier.kind), quoted(tier.name), decimal_text(tier.start),
                  decimal_text(tier.end), str(len(tier.items))]
        for item in tier.items:
            if tier.kind == 'IntervalTier':
                lines += [decimal_text(item.start), decimal_text(item.end), quoted(item.label)]
            else:
                lines += [decimal_text(item[0]), quoted(item[1])]
    Path(path).write_text('\n'.join(lines)+'\n',encoding='utf-8')
