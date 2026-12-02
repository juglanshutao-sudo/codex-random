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
        result.append(Entry(piece, start, end))
        start = end + 1
    return result


def aligned(left, right):
    diff = SequenceMatcher(None, [x.key for x in left], [x.key for x in right], autojunk=False)
    for op, a, b, c, d in diff.get_opcodes():
        if op == "equal":
            yield from zip(left[a:b], right[c:d])
        else:
            yield from ((x, None) for x in left[a:b])
            yield from ((None, y) for y in right[c:d])


def note(a, b, book, stride):
    if not (a and b):
        item = a or b
        kind = "删去" if a else "添入"
        label = item.piece.group or item.key[0]
        return f"{kind} · {label}　{item.piece.visible}"
    before, after = a.piece.visible, b.piece.visible
    if a.piece.group:
        ring = book["lexicon"][a.piece.group]
        want = ring[(ring.index(before) + stride) % len(ring)]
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
            for a, b in aligned(aa, bb):
                descriptor = note(a, b, left, stride)
                if descriptor:
                    pos = f"原{a.position if a else '∅'}／副{b.position if b else '∅'}"
                    notes.append(f"　{pos}　{descriptor}")
            output.extend(notes or ["　整行照录"])
            output.append("")
    return "\n".join(output)
