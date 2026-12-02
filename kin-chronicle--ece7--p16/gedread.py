"""A deliberately limited reader for the GEDCOM person/family chronology subset."""
import calendar
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
PHYSICAL_END = re.compile(r"\r\n|[\r\n]")
BANNED = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]")
LINE = re.compile(r"([0-9]{1,3}) (?:(@[^@\s]+@) )?([A-Za-z0-9_][\w.:-]*)(?: (.*))?")


@dataclass
class Row:
    line: int
    tag: str
    value: str
    xref: str
    children: list = field(default_factory=list)

    def sub(self, tag):
        return [row for row in self.children if row.tag == tag]


    def text_parts(self):
        rows = [self, *self.sub("CONT")]
        values = [r.value[1:] if r.value.startswith("@@") else r.value for r in rows]
        return "\n".join(values), [r.line for r in rows]


def read_records(text):
    roots, stack = [], []
    for number, raw in enumerate(PHYSICAL_END.split(text.removeprefix("\ufeff")), 1):
        if not raw:
            continue
        match = LINE.fullmatch(raw)
        if not match or BANNED.search(raw):
            raise ValueError(f"L{number} 无法解析 GEDCOM 行或含控制字符")
        level, xref, tag, value = match.groups()
        depth = int(level)
        if depth > len(stack):
            raise ValueError(f"L{number} 层级跳跃，无法确定归属")
        del stack[depth:]
        row = Row(number, tag.upper(), value or "", xref or "")
        (stack[-1].children if stack else roots).append(row)
        stack.append(row)
    if not roots or not any(r.tag == "INDI" for r in roots):
        raise ValueError("文件没有 INDI 记录")
    return roots


def date_part(raw):
    tokens = raw.removeprefix("GREGORIAN ").split()
    if not 1 <= len(tokens) <= 3 or not re.fullmatch(r"[0-9]{1,4}", tokens[-1]):
        raise ValueError
    year = int(tokens[-1])
    first_month, last_month = (1, 12) if len(tokens) == 1 else (MONTHS.index(tokens[-2]) + 1,) * 2
    first_day, last_day = 1, calendar.monthrange(year, last_month)[1]
    if len(tokens) == 3:
        if not re.fullmatch(r"[0-9]{1,2}", tokens[0]):
            raise ValueError
        first_day = last_day = int(tokens[0])
    return date(year, first_month, first_day).toordinal(), date(year, last_month, last_day).toordinal()


def date_bounds(value):
    """GEDCOM 7 dates. Unknown/approximate expressions never create hard bounds."""
    raw = " ".join(value.upper().split())
    try:
        if raw.startswith("BET "):
            start, end = raw[4:].split(" AND ")
            lo, hi = date_part(start)[0], date_part(end)[1]
            if lo > hi:
                return None, None, "reversed-range"
            return lo, hi, None
        for token in ("BEF ", "AFT "):
            if raw.startswith(token):
                lo, hi = date_part(raw[4:])
                return (None, hi, None) if token == "BEF " else (lo, None, None)
        if raw.startswith(("ABT ", "CAL ", "EST ")):
            return None, None, "approximate-date"
        if raw.startswith(("FROM ", "TO ")):
            return None, None, "period-on-event"
        return (*date_part(raw), None)
    except ValueError:
        return None, None, "invalid-or-unsupported-date"


def ordinal(day):
    return date.fromordinal(day).isoformat() if day is not None else None


def citations(rows):
    found = []
    for row in rows:
        for source in row.sub("SOUR"):
            pages = [p.text_parts() for p in source.sub("PAGE")]
            found.append({"line": source.line, "source": source.value,
                          "pages": [text for text, _ in pages],
                          "page_lines": [lines for _, lines in pages]})
    return found


def observations(person, tag, note):
    """Alternative accounts use a conservative hull; an unknown alternative opens both ends."""
    claims = []
    for event in person.sub(tag):
        dates = event.sub("DATE")
        if not dates:
            claims.append((None, None, {"event_line": event.line, "date_line": None,
                                         "raw": "", "sources": citations([event])}))
            note("undated-event", [event.line], f"{person.xref} {tag} 无日期")
        for row in dates:
            lo, hi, kind = date_bounds(row.value)
            if event.value not in ("", "Y"):
                lo, hi, kind = None, None, "unrecognized-event-assertion"
            evidence = {"event_line": event.line, "date_line": row.line, "raw": row.value,
                        "sources": citations([event, row])}
            phrases = [p.text_parts()[0] for p in row.sub("PHRASE")]
            if phrases:
                evidence["phrases"] = phrases
            claims.append((lo, hi, evidence))
            if kind:
                note(kind, [row.line], f"{person.xref} {tag} {row.value}")
    if len(claims) > 1:
        note("alternative-claims", [c[2]["date_line"] or c[2]["event_line"] for c in claims],
             f"{person.xref} {tag} 有多个说法，分别检验每个候选")
    lo = min(c[0] for c in claims) if claims and all(c[0] is not None for c in claims) else None
    hi = max(c[1] for c in claims) if claims and all(c[1] is not None for c in claims) else None
    return lo, hi, [c[2] for c in claims], [(c[0], c[1]) for c in claims] or [(None, None)]


def identities(roots, note):
    by_id = defaultdict(list)
    for row in roots:
        if row.xref:
            by_id[row.xref].append(row)
        elif row.tag in ("INDI", "FAM"):
            note("missing-id", [row.line], f"{row.tag} 缺少标识，跳过记录")
    for key, rows in by_id.items():
        if len(rows) > 1:
            note("duplicate-id", [r.line for r in rows], f"{key} 指向多份记录，排除该标识")
    return {key: rows[0] for key, rows in by_id.items() if len(rows) == 1}
