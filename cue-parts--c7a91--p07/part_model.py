"""Parse a local TEI P5 performance text into scene-scoped rehearsal events."""
from collections import defaultdict
from dataclasses import dataclass, field
import re
import unicodedata
import xml.etree.ElementTree as ET

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
MAX_INPUT = 16 << 20


def clean(text):
    return " ".join(text.split())


def tag(node):
    return node.tag[len(TEI):] if node.tag.startswith(TEI) else ""


def content(node):
    return clean("".join(node.itertext())) if node is not None else ""


def direction_text(element):
    """Read a settled performance direction, including tails after editorial notes."""
    def pieces(node):
        name = tag(node)
        if name in {"note", "fw"}:
            return
        if name in {"app", "choice", "gap"}:
            raise ValueError(f"resolve editorial <{name}> in stage direction")
        if name == "lb":
            yield " "
        yield node.text or ""
        for child in node:
            yield from pieces(child)
            yield child.tail or ""
    return clean("".join(pieces(element)))


def tokens(text):
    """Yield spans; Han ideographs are individual cue units."""
    def han(char):
        return unicodedata.name(char, "").startswith(("CJK UNIFIED IDEOGRAPH", "CJK COMPATIBILITY IDEOGRAPH"))

    def word(char):
        return char.isalnum() or unicodedata.category(char).startswith("M")

    i = 0
    while i < len(text):
        if han(text[i]):
            yield i, i + 1
            i += 1
        elif word(text[i]):
            start = i
            i += 1
            while i < len(text) and not han(text[i]):
                if word(text[i]):
                    i += 1
                elif (text[i] in "'’‐‑-" and i + 1 < len(text)
                      and word(text[i + 1]) and not han(text[i + 1])):
                    i += 1
                else:
                    break
            yield start, i
        else:
            i += 1


def key(text):
    return unicodedata.normalize("NFC", text.casefold()).translate(str.maketrans("’‐‑", "'--"))


def fragments(node):
    out = []

    def walk(element):
        name = tag(element)
        if name in {"speaker", "note", "fw"}:
            return
        if name == "stage":
            if direction := direction_text(element):
                out.append(("stage", direction))
            return
        if name in {"app", "choice", "gap"}:
            raise ValueError(f"resolve editorial <{name}> in speech before making a rehearsal copy")
        block = name in {"l", "p", "ab", "lg", "lb"}
        if block:
            out.append(("break", ""))
        if element.text:
            out.append(("text", element.text))
        for child in element:
            walk(child)
            if child.tail:
                out.append(("text", child.tail))
        if block:
            out.append(("break", ""))

    walk(node)
    lines, line = [], []
    for kind, value in out + [("break", "")]:
        if kind == "break":
            if any(txt.strip() for _, txt in line):
                lines.append(line)
            line = []
        elif kind == "text" and line and line[-1][0] == kind:
            line[-1] = (kind, line[-1][1] + value)
        else:
            line.append((kind, value))
    return [[{"kind": kind, "text": re.sub(r"\s+", " ", value)} for kind, value in line]
            for line in lines]


@dataclass
class Speech:
    ref: str
    position: int
    roles: list
    label: str
    lines: list
    spoken: str = field(init=False)
    spans: list = field(init=False)
    words: tuple = field(init=False)

    def __post_init__(self):
        self.spoken = clean(" ".join("".join(f["text"] if f["kind"] == "text" else " " for f in line)
                                     for line in self.lines))
        self.spans = list(tokens(self.spoken))
        self.words = tuple(key(self.spoken[a:b]) for a, b in self.spans)

    def source(self):
        return {"id": self.ref, "speech": self.position, "speaker": self.label}


@dataclass
class Scene:
    title: str
    events: list = field(default_factory=list)


def read_play(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("input exceeds 16 MiB")
    xml = raw.decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml, re.I):
        raise ValueError("external declarations and DTDs are unsupported")
    root = ET.fromstring(xml)
    if root.tag != TEI + "TEI":
        raise ValueError("expected a TEI P5 <TEI> root with the TEI namespace")
    ids = set()
    for element in root.iter():
        ident = element.get(XML_ID)
        if ident and ident in ids:
            raise ValueError(f"duplicate xml:id: {ident}")
        ids.add(ident)
    body = root.find(f"{TEI}text/{TEI}body")
    if body is None:
        raise ValueError("expected text/body")
    title = content(root.find(f"{TEI}teiHeader/{TEI}fileDesc/{TEI}titleStmt/{TEI}title")) or path.stem
    cast = {}
    for name, label in [("person", "persName"), ("personGrp", "name"), ("castItem", "role"), ("role", "")]:
        for elem in root.iter(TEI + name):
            if ident := elem.get(XML_ID):
                cast[ident] = (content(elem.find(TEI + label)) if label else content(elem)) or ident
    scenes = []
    last_scope = None
    divisions = {"div", "div1", "div2", "div3", "div4", "div5", "div6", "div7"}
    child_counts = defaultdict(int)
    speech_number = 0

    def visit(element, labels, scope):
        nonlocal last_scope, speech_number
        name = tag(element)
        if name in divisions:
            typ = element.get("type", "section").replace("_", " ").title()
            child_counts[(scope, typ)] += 1
            number = element.get("n", str(child_counts[(scope, typ)]))
            heading = content(element.find(TEI + "head"))
            labels = [*labels, f"{typ} {number}" + (f" · {heading}" if heading else "")]
            scope = element
        if name in {"sp", "stage"}:
            if last_scope is not scope:
                scenes.append(Scene(" / ".join(labels) or "Play"))
                last_scope = scope
                speech_number = 0
            scene = scenes[-1]
            if name == "stage":
                if value := direction_text(element):
                    scene.events.append(value)
                return
            speech_number += 1
            refs = element.get("who", "").split()
            if any(not ref.startswith("#") or len(ref) == 1 for ref in refs):
                raise ValueError("sp/@who must use local #role references")
            roles = list(dict.fromkeys(ref[1:] for ref in refs))
            label = content(element.find(TEI + "speaker")) or " + ".join(cast.get(r, r) for r in roles) or "Unlabelled voice"
            for role in roles:
                cast.setdefault(role, label if len(roles) == 1 else role)
            # A slash is forbidden in xml:id and distinguishes a synthetic locator.
            ref = element.get(XML_ID, f"scene{len(scenes)}/sp{speech_number}")
            scene.events.append(Speech(ref, speech_number, roles, label, fragments(element)))
            return
        if name in {"note", "fw", "head", "castList"}:
            return
        if name in {"app", "choice"}:
            raise ValueError(f"resolve editorial <{name}> before making a rehearsal copy")
        for child in element:
            visit(child, labels, scope)

    visit(body, [], body)
    if not any(isinstance(event, Speech) for s in scenes for event in s.events):
        raise ValueError("no sp elements found in text/body")
    return title, cast, scenes


def make_part(play, roles, tail, extend_to=None):
    if not 1 <= tail <= 32:
        raise ValueError("cue length must be between 1 and 32")
    cap = tail if extend_to is None else extend_to
    if not tail <= cap <= 32:
        raise ValueError("extended cue limit must be between the cue length and 32")
    title, cast, scenes = play
    roles = list(dict.fromkeys(r.removeprefix("#") for r in roles))
    if not roles or (unknown := [r for r in roles if r not in cast]):
        raise ValueError("choose a listed role" + (f": {', '.join(unknown)}" if roles else ""))
    result = {"title": title, "roles": {r: cast[r] for r in roles}, "cue_units": tail, "scenes": []}
    if extend_to is not None:
        result["max_cue_units"] = cap
    for index, scene in enumerate(scenes, 1):
        previous, pending, cards = None, [], []
        suffixes = defaultdict(list)
        for event in scene.events:
            if isinstance(event, Speech) and event.words:
                for n in range(1, min(cap, len(event.words)) + 1):
                    suffixes[event.words[-n:]].append(event)
        for event in scene.events:
            if isinstance(event, str):
                pending.append(event)
                continue
            selected = bool(set(roles).intersection(event.roles))
            if selected:
                cue = None
                similar = []
                if previous:
                    for length in range(tail, cap+1):
                        heard = previous.words[-length:]
                        if len(suffixes[heard]) == 1 or length >= len(previous.words):
                            break
                    start = previous.spans[-len(heard)][0]
                    cue = {**previous.source(), "text": previous.spoken[start:]}
                    similar = [s.source() for s in suffixes[heard] if s is not previous]
                cards.append({**event.source(), "roles": event.roles, "cue": cue, "also_at": similar,
                              "directions": pending.copy(), "lines": event.lines})
                pending.clear()
            if event.words:
                previous = event
                pending.clear()
                if not selected:
                    trailing = []
                    for line in event.lines:
                        for fragment in line:
                            if fragment["kind"] == "stage":
                                trailing.append(fragment["text"])
                            elif any(tokens(fragment["text"])):
                                trailing.clear()
                    pending.extend(trailing)
            elif not selected:
                pending.extend(f["text"] for line in event.lines for f in line if f["kind"] == "stage")
        if cards:
            result["scenes"].append({"number": index, "title": scene.title, "parts": cards})
    if not result["scenes"]:
        raise ValueError("selected roles have no attributed speeches in text/body")
    return result
