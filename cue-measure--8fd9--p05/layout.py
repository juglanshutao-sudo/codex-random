"""Constrained, deterministic line layout. Widths are terminal cells."""
from html import unescape
import re
import unicodedata
from dataclasses import dataclass
from wcwidth import iter_graphemes, wcswidth

OPEN = frozenset("（([【〔［｛《〈「『‘“«‹")
CLOSE = frozenset("，。！？；：、）)]】〕］｝》〉」』’”»›,.!?;:%％…")
WEAK = {"a", "an", "the", "to", "of", "in", "for", "at", "by", "with", "and", "or"}
TOKEN = re.compile(r"<[^>\n]*>|&(?:#[xX][0-9a-fA-F]+|#[0-9]+|[A-Za-z][A-Za-z0-9]*);|.", re.S)
TAG = re.compile(r"</?(?:b|i|u|c|v|lang)(?:\.[^\s.<>]+)*(?:[ \t]+[^<>]*)?>")
JOINERS = {"\u00a0", "\u202f", "\u2060", "\ufeff"}


class Manual(ValueError):
    """Cue needs typographic judgement or uses unsupported markup."""


@dataclass
class Cell:
    visual: str
    raw: str
    tags: str
    width: int


def cells(payload):
    raw_chars = []
    visible = []
    tags = ""
    for token in TOKEN.findall(payload):
        if token.startswith("<"):
            if not TAG.fullmatch(token):
                raise Manual("special-markup")
            tags += token
            continue
        char = unescape(token) if token.startswith("&") and len(token) > 1 else token
        if len(char) != 1:
            raise Manual("unsupported-entity")
        raw_chars.append((tags, token))
        visible.append(char)
        tags = ""
    result = []
    offset = 0
    for cluster in iter_graphemes("".join(visible)):
        pieces = raw_chars[offset:offset + len(cluster)]
        offset += len(cluster)
        raw = "".join(p + r for p, r in pieces)
        width = wcswidth(cluster)
        if width < 0 and cluster != "\n":
            raise Manual("control-character")
        result.append(Cell(cluster, raw, "".join(p for p, _ in pieces), width))
    if tags and result:
        result[-1].raw += tags
        result[-1].tags += tags
    return result


def east_asian(char):
    return unicodedata.east_asian_width(char[0]) in ("F", "W")


def segments(payload):
    seq = cells(payload)
    if not seq or seq[0].visual in (" ", "\n") or seq[-1].visual in (" ", "\n"):
        raise Manual("fixed-spacing")
    units, gaps = [], []
    pending = []
    for cell in seq:
        if cell.visual in (" ", "\n"):
            pending.append(cell)
            continue
        # A pre-existing line between ideographs need not insert a Latin space.
        between_wide = units and east_asian(units[-1].visual) and east_asian(cell.visual)
        space = bool(pending) and (not between_wide or any(c.visual == " " for c in pending))
        # Retain all tags attached to the whitespace even when that whitespace moves.
        gap_tags = "".join(c.tags for c in pending)
        gaps.append((gap_tags, int(space)))
        units.append(cell)
        pending = []
    return units, gaps


def candidates(units, gaps):
    costs = {0: 0, len(units): 0}
    word = ""
    for i in range(1, len(units)):
        left, right = units[i - 1].visual, units[i].visual
        word = (word + left) if left.isalpha() else ""
        if left in JOINERS or right in JOINERS or left in OPEN or right in CLOSE:
            if gaps[i][1]:
                word = ""
            continue
        if gaps[i][1] or east_asian(left) or east_asian(right):
            if left in "。！？.!?；;，,、：:":
                costs[i] = 0
            elif word.casefold() in WEAK:
                costs[i] = 180
            else:
                costs[i] = 18
        if gaps[i][1]:
            word = ""
        else:
            # Only a suffix the size of a short function word is needed.
            word = word[-8:]
    return costs


def choose(widths, spaces, costs, limit, max_lines):
    """Minimize (line count, sum(square slack + boundary penalty))."""
    prefix = [0]
    for width, space in zip(widths, spaces):
        prefix.append(prefix[-1] + width + space)
    ends = sorted(costs)
    previous = {0: (0, ())}
    for _ in range(max_lines):
        current = {}
        for index, end in enumerate(ends[1:], 1):
            for prior in range(index - 1, -1, -1):
                start = ends[prior]
                used = prefix[end] - prefix[start] - spaces[start]
                if used > limit:
                    break
                if start not in previous:
                    continue
                score, cuts = previous[start]
                choice = (score + (limit - used) ** 2 + costs[end], cuts + (end,))
                if end not in current or choice < current[end]:
                    current[end] = choice
        if len(widths) in current:
            return current[len(widths)][1]
        previous = current
        if not previous:
            break
    return None


def measure(payload):
    lines = payload.split("\n")
    widths = [sum(c.width for c in cells(line)) for line in lines]
    count = sum(c.width > 0 and not c.visual.isspace()
                for line in lines for c in cells(line))
    return widths, count


def arrange(payload, limit, max_lines):
    try:
        before, count = measure(payload)
        speaker_lines = 0
        for line in payload.splitlines():
            leading_tags = re.match(r"\s*(?:<[^>]+>\s*)*", line)
            visible_start = line[leading_tags.end():]
            if visible_start.startswith(("-", "–", "—")) or re.search(r"<v[ .]", leading_tags.group()):
                speaker_lines += 1
        if speaker_lines >= 2:
            raise Manual("speaker-lines")
        units, gaps = segments(payload)
        cuts = choose([c.width for c in units], [g[1] for g in gaps],
                      candidates(units, gaps), limit, max_lines)
        if cuts is None:
            raise Manual("no-fit")
    except Manual as err:
        return payload, locals().get("before"), locals().get("count"), str(err)
    breaks = set(cuts[:-1])
    out = []
    for i, (cell, (tags, space)) in enumerate(zip(units, gaps)):
        out.extend((tags, "\n" if i in breaks else " " * space, cell.raw))
    return "".join(out), before, count, None
