"""Token positions for scalar Core CIF 1 cell tags, without rewriting a document."""
from dataclasses import dataclass
from decimal import Decimal
import math
import re

AXES = ("a", "b", "c", "alpha", "beta", "gamma")
TAGS = dict(zip(AXES, ["_cell_length_" + x for x in AXES[:3]] +
                ["_cell_angle_" + x for x in AXES[3:]]))
TAGS["volume"] = "_cell_volume"
FIELDS = {v: k for k, v in TAGS.items()}
UNITS = dict(zip(AXES + ("volume",), ["Å"]*3 + ["°"]*3 + ["Å³"]))


@dataclass(frozen=True)
class Token:
    text: str
    offset: int
    line: int
    column: int

    @property
    def control(self):
        s = self.text.lower()
        return (s.startswith(("_", "data_", "save_")) or
                s in {"loop_", "stop_", "global_"})


def tokens(source):
    """Keep delimiters and original offsets. Comments start between tokens."""
    i, line, column = 0, 1, 1
    while i < len(source):
        start = i
        c = source[i]
        if c.isspace():
            while i < len(source) and source[i].isspace():
                i += 1
        elif c == '#':
            i = source.find('\n', i)
            if i == -1:
                i = len(source)
        elif c == ';' and column == 1:
            end = source.find('\n;', i + 1)
            if end < 0:
                raise ValueError(f"L{line}: 分号文本未闭合")
            i = end + 2
            if i < len(source) and not source[i].isspace():
                raise ValueError(f"L{line}: 分号文本结束符后缺少分隔")
            yield Token(source[start:i], start, line, column)
        else:
            if c in "'\"":
                i += 1
                while i < len(source):
                    if source[i] in "\r\n":
                        raise ValueError(f"L{line}: 引号未闭合")
                    if source[i] == c and (i+1 == len(source) or source[i+1].isspace()):
                        break
                    i += 1
                if i == len(source):
                    raise ValueError(f"L{line}: 引号未闭合")
                i += 1
            else:
                while i < len(source) and not source[i].isspace():
                    i += 1
            yield Token(source[start:i], start, line, column)
        span = source[start:i]
        if '\n' in span:
            line += span.count('\n')
            column = len(span) - span.rfind('\n')
        else:
            column += len(span)


class CellBlock(dict):
    """Scalar cell tokens plus the tag inventory used to identify publication blocks."""

    def __init__(self):
        super().__init__()
        self.tags = set()

    @property
    def publication_only(self):
        return bool(self.tags) and all(tag.startswith(("_publ_", "_journal_", "_citation_"))
                                       for tag in self.tags)


def parse(source):
    if source.startswith("#\\#CIF_2"):
        raise ValueError("仅支持 CIF 1 标量晶胞字段")
    if '\r' in source.replace('\r\n', ''):
        raise ValueError("请先将单 CR 换行转换为 LF 或 CRLF")
    items = list(tokens(source))
    blocks = {}
    block = None
    seen_blocks = set()
    i = 0
    while i < len(items):
        t = items[i]
        key = t.text.lower()
        i += 1
        if key.startswith("data_"):
            if len(key) == 5 or key in seen_blocks:
                raise ValueError(f"L{t.line}: 数据块名称缺失或重复 ({t.text})")
            seen_blocks.add(key)
            block = CellBlock()
            seen = block.tags
            blocks[t.text[5:]] = block
        elif block is None:
            raise ValueError(f"L{t.line}: 需要 data_ 数据块")
        elif key == "loop_":
            headers = []
            while i < len(items) and items[i].text.startswith('_'):
                tag = items[i].text.lower()
                if tag in seen or tag in FIELDS:
                    raise ValueError(f"L{items[i].line}: 重复标签或循环中的晶胞字段 {tag}，需要唯一标量")
                seen.add(tag)
                headers.append(tag)
                i += 1
            start = i
            while i < len(items) and not items[i].control:
                i += 1
            if not headers or start == i or (i-start) % len(headers):
                raise ValueError(f"L{t.line}: 循环表头或数据行不完整")
        elif key.startswith('_'):
            if key in seen:
                raise ValueError(f"L{t.line}: 重复标签 {key}")
            seen.add(key)
            if i == len(items) or items[i].control:
                raise ValueError(f"L{t.line}: {key} 缺少值")
            if key in FIELDS:
                block[FIELDS[key]] = items[i]
            elif any(key.startswith(v + "_") for v in FIELDS) and not key.endswith(('_su','_esd')):
                raise ValueError(f"L{t.line}: 不支持的晶胞字段/单位 {key}，请用标准单位 Å、°、Å³")
            if key.endswith(('_su','_esd')) and key.rsplit('_', 1)[0] in FIELDS:
                raise ValueError(f"L{t.line}: 独立 s.u. 字段 {key} 需先转换为括号记法")
            i += 1
        else:
            raise ValueError(f"L{t.line}: 未支持的 CIF 结构或游离值 {key[:50]}")
    if not blocks:
        raise ValueError("找不到 data_ 数据块")
    return blocks


NUMBER = re.compile(r'([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))(?:[eE]([+-]?[0-9]+))?(?:\(([0-9]+)\))?\Z')


def number(raw):
    if raw in {".", "?"}:
        return None, None
    m = NUMBER.fullmatch(raw)
    if not m:
        raise ValueError(f"无效 CIF 数字 {raw!r}，应为未加引号的数值（可带末位括号）")
    mantissa, exp_raw, digits = m.groups()
    exp = int(exp_raw or "0")
    if abs(exp) > 308 or len(raw) > 400:
        raise ValueError("数值或指数超出计算范围")
    # Construct digit/exponent strings directly. Avoid context rounding in scaleb().
    value = Decimal(f'{mantissa}e{exp}')
    places = len(mantissa.partition('.')[2])
    su = Decimal(f'{digits}e{exp-places}') if digits is not None else None
    for v in (value, su):
        if v is not None and (not math.isfinite(float(v)) or (v != 0 and float(v) == 0)):
            raise ValueError("数值无法用双精度表示")
    return float(value), None if su is None else float(su)
