"""Portable, one-based page label ranges."""
from bisect import bisect_right
from dataclasses import asdict, dataclass
import json

FORMAT = "folio-map/1"
STYLES = {"decimal": "/D", "roman-upper": "/R", "roman-lower": "/r",
          "alpha-upper": "/A", "alpha-lower": "/a", "literal": None}
ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
         (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
         (5, "V"), (4, "IV"), (1, "I")]
MAX_LABEL = 4096

class FolioError(ValueError):
    pass

def integer(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise FolioError(f"{field} must be a positive integer")
    return int(value)

def suffix(style, n):
    if style == "literal":
        return ""
    if style == "decimal":
        return str(n)
    if style.startswith("alpha"):
        copies, letter = divmod(n - 1, 26)
        if copies >= MAX_LABEL:
            raise FolioError("alphabetic page label exceeds the 4096-character limit")
        text = chr(65 + letter) * (copies + 1)
    else:
        if n // 1000 > MAX_LABEL:
            raise FolioError("Roman page label exceeds the 4096-character limit")
        parts = []
        for weight, symbol in ROMAN:
            count, n = divmod(n, weight)
            parts.append(symbol * count)
        text = "".join(parts)
    return text.lower() if style.endswith("lower") else text

# The ones, tens and hundreds digits have the same Roman length pattern.
_DIGIT_LENGTHS = (0, 1, 2, 3, 2, 1, 2, 3, 4, 2)
_ROMAN_TAIL = tuple(sum(_DIGIT_LENGTHS[d] for d in (n//100, n//10 % 10, n % 10))
                    for n in range(1000))

def longest_roman(first, last):
    # A larger number with the same residue adds an M, so only the final
    # 1,000 consecutive numbers could attain the maximum.
    first = max(first, last - 999)
    left, lo = divmod(first, 1000)
    right, hi = divmod(last, 1000)
    if left == right:
        return left + max(_ROMAN_TAIL[lo:hi + 1])
    return max(left + max(_ROMAN_TAIL[lo:]), right + max(_ROMAN_TAIL[:hi + 1]))

_ROMAN_VALUE = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)

def parse_suffix(style, text):
    """Return the canonical number, or None if this text cannot be generated."""
    if not text or not text.isascii():
        return None
    if style == "decimal":
        return int(text) if text.isdecimal() and text[0] != "0" else None
    if style.endswith("upper") and not text.isupper():
        return None
    if style.endswith("lower") and not text.islower():
        return None
    upper = text.upper()
    if style.startswith("alpha"):
        letter = upper[0]
        if not "A" <= letter <= "Z" or upper != letter * len(upper):
            return None
        return (len(upper) - 1) * 26 + ord(letter) - ord("A") + 1
    n = previous = 0
    for ch in reversed(upper):
        value = _ROMAN_VALUE.get(ch)
        if value is None:
            return None
        n += -value if value < previous else value
        previous = value
    # Non-canonical strings such as IIX must never match a valid page label.
    return n if n > 0 and suffix(style, n) == text else None

@dataclass(frozen=True)
class Section:
    page: int
    style: str
    prefix: str = ""
    start: int = 1

    def label(self, page):
        value = self.prefix + suffix(self.style, self.start + page - self.page)
        if len(value) > MAX_LABEL:
            raise FolioError("page label exceeds the 4096-character limit")
        return value

class LabelMap:
    def __init__(self, pages, sections):
        self.pages = integer(pages, "pages")
        self.sections = tuple(sections)
        self.starts = tuple(s.page for s in self.sections)
        if not self.starts or self.starts[0] != 1:
            raise FolioError("ranges must start on physical page 1")
        for i, s in enumerate(self.sections):
            integer(s.page, "range page")
            integer(s.start, "numbering start")
            if s.page > self.pages or (i and s.page <= self.starts[i - 1]):
                raise FolioError("range pages must increase strictly within the PDF page count")
            if not isinstance(s.style, str) or s.style not in STYLES:
                raise FolioError(f"unsupported numbering style {s.style!r}")
            if not isinstance(s.prefix, str):
                raise FolioError("prefix must be a string")
            try:
                s.prefix.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise FolioError("prefix contains an invalid Unicode surrogate") from exc
            if s.style == "literal" and s.start != 1:
                raise FolioError("literal ranges cannot specify a start other than 1")
            end = self.end(i)
            if s.style.startswith("roman"):
                last = s.start + end - s.page
                if len(s.prefix) + longest_roman(s.start, last) > MAX_LABEL:
                    raise FolioError("page label exceeds the 4096-character limit")
            else:
                s.label(end)

    def end(self, index):
        return self.starts[index + 1] - 1 if index + 1 < len(self.sections) else self.pages

    def label(self, page):
        integer(page, "page")
        if page > self.pages:
            raise FolioError(f"physical page must be within 1..{self.pages}")
        return self.sections[bisect_right(self.starts, page) - 1].label(page)

    def find(self, label):
        spans = []
        if len(label) > MAX_LABEL:
            return spans
        for i, section in enumerate(self.sections):
            if not label.startswith(section.prefix):
                continue
            tail = label[len(section.prefix):]
            if section.style == "literal":
                if tail:
                    continue
                first, last = section.page, self.end(i)
            else:
                number = parse_suffix(section.style, tail)
                if number is None:
                    continue
                first = last = section.page + number - section.start
                if first < section.page or last > self.end(i):
                    continue
            if spans and spans[-1][1] + 1 == first:
                spans[-1][1] = last
            else:
                spans.append([first, last])
        return spans

    def record(self):
        return {"format": FORMAT, "pages": self.pages,
                "ranges": [asdict(item) for item in self.sections]}

def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise FolioError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj

def read_map(path):
    with path.open(encoding="utf-8-sig") as stream:
        content = json.load(stream, object_pairs_hook=unique_keys)
    if not isinstance(content, dict) or set(content) != {"format", "pages", "ranges"}:
        raise FolioError("map needs exactly format, pages and ranges")
    if content["format"] != FORMAT or not isinstance(content["ranges"], list):
        raise FolioError(f"expected {FORMAT} and a ranges array")
    sections = []
    for index, obj in enumerate(content["ranges"], 1):
        if (not isinstance(obj, dict) or not {"page", "style"} <= set(obj)
                or set(obj) - {"page", "style", "start", "prefix"}):
            raise FolioError(f"invalid fields in range {index}")
        sections.append(Section(**obj))
    return LabelMap(content["pages"], sections)
