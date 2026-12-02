"""Reading-copy apparatus. Coordinates count visible Unicode characters."""
from dataclasses import dataclass
from difflib import SequenceMatcher

from loom import Piece, digest, require, scan


@dataclass(frozen=True)
class Entry:
    piece: Piece
    first: int
    last: int

    @property
    def key(self):
        return ("词", self.piece.group) if self.piece.group else ("保护" if self.piece.protected else "底字",)

    @property
    def position(self):
        return str(self.first) if self.first == self.last else f"{self.first}–{self.last}"


def entries(line, book):
    result, start = [], 1
    for piece in scan(line, book["lexicon"]):
        end = start + len(piece.visible) - 1
        if piece.group or piece.protected:
            result.append(Entry(piece, start, end))
        else:
            # Plain runs can merge across an insertion. Single code points keep
            # an unchanged prefix or suffix available as surrounding context.
            for pos, char in enumerate(piece.visible, start):
                result.append(Entry(Piece(char, char), pos, pos))
        start = end + 1
    return result


def expected(piece, book, stride):
    if not piece.group:
        return piece.visible
    ring = book["lexicon"][piece.group]
    return ring[(ring.index(piece.visible) + stride) % len(ring)]


def matches(left, right):
    """Match the common ends cheaply before looking for interior anchors."""
    first = 0
    end_a, end_b = len(left), len(right)
    while first < min(end_a, end_b) and left[first] == right[first]:
        first += 1
    if first:
        yield 0, 0, first
    while first < min(end_a, end_b) and left[end_a - 1] == right[end_b - 1]:
        end_a -= 1
        end_b -= 1
    if first < min(end_a, end_b):
        diff = SequenceMatcher(None, left[first:end_a], right[first:end_b], autojunk=False)
        for a, b, size in diff.get_matching_blocks():
            if size:
                yield a + first, b + first, size
    if end_a < len(left):
        yield end_a, end_b, len(left) - end_a


def aligned(left, right, book, stride, level=0):
    # Anchor expected readings first, then literal readings the author kept.
    # Only pair remaining spans by type inside the gaps between those anchors.
    if level == 0:
        lkeys = [(x.key, expected(x.piece, book, stride)) for x in left]
        rkeys = [(x.key, x.piece.visible) for x in right]
    elif level == 1:
        lkeys = [(x.key, x.piece.visible) for x in left]
        rkeys = [(x.key, x.piece.visible) for x in right]
    else:
        lkeys = [x.key for x in left]
        rkeys = [x.key for x in right]

    def gap(a, b):
        if a and b and level < 2:
            yield from aligned(a, b, book, stride, level + 1)
        else:
            yield from ((item, None) for item in a)
            yield from ((None, item) for item in b)

    i = j = 0
    for a, b, size in matches(lkeys, rkeys):
        yield from gap(left[i:a], right[j:b])
        yield from zip(left[a:a + size], right[b:b + size])
        i, j = a + size, b + size
    yield from gap(left[i:], right[j:])


def plain_span(items):
    if items:
        value = "".join(item.piece.visible for item in items)
        return Entry(Piece(value, value), items[0].first, items[-1].last)


def changes(pairs):
    """Combine adjacent ordinary edits for a readable note with exact bounds."""
    a_run, b_run = [], []
    for a, b in pairs:
        plain = all(not x.piece.group and not x.piece.protected for x in (a, b) if x)
        if plain and (not a or not b or a.piece.visible != b.piece.visible):
            if a:
                a_run.append(a)
            if b:
                b_run.append(b)
            continue
        if a_run or b_run:
            yield plain_span(a_run), plain_span(b_run)
            a_run, b_run = [], []
        if not plain:
            yield a, b
    if a_run or b_run:
        yield plain_span(a_run), plain_span(b_run)


def note(a, b, book, stride):
    if not (a and b):
        item = a or b
        kind = "删去" if a else "添入"
        label = item.piece.group or item.key[0]
        return f"{kind} · {label}　{item.piece.visible}"
    before, after = a.piece.visible, b.piece.visible
    if a.piece.group:
        want = expected(a.piece, book, stride)
        if want != after:
            kind = f"另行改词（依原词环应为「{want}」）"
        else:
            kind = "按环换词" if before != after else "整圈同读"
        return f"{kind} · {a.piece.group}　{before} → {after}"
    if before != after:
        kind = "保护区改字" if a.piece.protected else "底字改动"
        return f"{kind}　{before} → {after}"
    if a.piece.protected:
        return f"保留原字　{before}"
    return ""


def collate(left, right, stride):
    output = [left["title"] + "　·　对读校样", f"原稿 {digest(left)}", f"副稿 {digest(right)}",
              f"按原词环核对位移 {stride:+d}。字位从 1 起，包含标点。", ""]
    left_shape = [len(s["lines"]) for s in left["stanzas"]]
    right_shape = [len(s["lines"]) for s in right["stanzas"]]
    require(left_shape == right_shape, "两稿的节数或分行不同。请先对齐节与行，再校对词位。")
    for field in ("title", "imprint", "titles"):
        if left[field] != right[field]:
            output.append(f"刊记差异 · {field}　{left[field]} → {right[field]}")
    if right["phase"] != left["phase"] + stride:
        output.append(f"相位差异　预期 {left['phase'] + stride}，实为 {right['phase']}")
    for group in sorted(left["lexicon"].keys() | right["lexicon"].keys()):
        before, after = left["lexicon"].get(group), right["lexicon"].get(group)
        if before != after:
            output.append(f"词表差异 · {group}　{before} → {after}")
    for s, (one, two) in enumerate(zip(left["stanzas"], right["stanzas"]), 1):
        place = one["place"]
        if place != two["place"]:
            place += " → " + two["place"]
        for n, (la, lb) in enumerate(zip(one["lines"], two["lines"]), 1):
            aa, bb = entries(la, left), entries(lb, right)
            first = "".join(x.piece.visible for x in aa)
            other = "".join(x.piece.visible for x in bb)
            output += [f"§{s:02d}.{n:02d}　{place}", "原　" + first]
            if other != first:
                output.append("副　" + other)
            notes = []
            for a, b in changes(aligned(aa, bb, left, stride)):
                descriptor = note(a, b, left, stride)
                if descriptor:
                    pos = f"原{a.position if a else '∅'}／副{b.position if b else '∅'}"
                    notes.append(f"　{pos}　{descriptor}")
            output.extend(notes or ["　整行照录"])
            output.append("")
    return "\n".join(output)
