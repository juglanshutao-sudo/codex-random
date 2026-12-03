"""Read and transpose one ChordPro chart while retaining its lyric anchors."""
from dataclasses import dataclass
import re

NATURAL = dict(zip("CDEFGAB", [0, 2, 4, 5, 7, 9, 11]))
MAJOR = "C Db D Eb E F F# G Ab A Bb B".split()
MINOR = "C C# D Eb E F F# G G# A Bb B".split()
SPELLINGS = {
    "sharps": "C C# D D# E F F# G G# A A# B".split(),
    "flats": "C Db D Eb E F Gb G Ab A Bb B".split(),
}
NOTE = r"[A-G](?:#{1,2}|b{1,2}|♯{1,2}|♭{1,2})?"
KEY = re.compile(rf"({NOTE})(m?)")
QUALITY = re.compile(r"(?:(?:maj|min|dim|aug|sus|add|omit|alt|no|M|m|Δ|°|ø|o|[-+()#,b♯♭0-9])|/9)*")
BRACKET = re.compile(r"\[([^\[\]]*)\]")
METADATA = set("title subtitle artist composer lyricist arranger copyright album year time tempo duration key capo".split())
COMMENTS = {"comment", "comment_italic", "comment_box", "highlight"}
SECTIONS = {"verse", "chorus", "bridge"}
ALIASES = {"t":"title", "st":"subtitle", "c":"comment", "ci":"comment_italic", "cb":"comment_box",
           "soc":"start_of_chorus", "eoc":"end_of_chorus", "sov":"start_of_verse", "eov":"end_of_verse",
           "sob":"start_of_bridge", "eob":"end_of_bridge"}


class ChartError(ValueError):
    pass


def plain(text):
    return text.replace("♯", "#").replace("♭", "b")


def pitch(note):
    note = plain(note)
    return (NATURAL[note[0]] + note.count("#") - note.count("b")) % 12


@dataclass(frozen=True)
class Key:
    tonic: str
    mode: str

    @classmethod
    def parse(cls, text):
        match = KEY.fullmatch(plain(text.strip()))
        if not match:
            raise ChartError(f"invalid key {text!r}; use a tonic such as Eb or F#m")
        return cls(*match.groups())

    def __str__(self):
        return self.tonic + self.mode

    def shift(self, semitones):
        if semitones % 12 == 0:
            return self
        names = MINOR if self.mode else MAJOR
        return Key(names[(pitch(self.tonic) + semitones) % 12], self.mode)


def spell(note, before, after, spelling):
    target = pitch(note) + pitch(after.tonic) - pitch(before.tonic)
    if spelling in SPELLINGS:
        return SPELLINGS[spelling][target % 12]
    letters = list(NATURAL)
    distance = letters.index(after.tonic[0]) - letters.index(before.tonic[0])
    letter = letters[(letters.index(note[0]) + distance) % 7]
    alteration = (target - NATURAL[letter] + 6) % 12 - 6
    if abs(alteration) <= 2:
        return letter + ("#" * alteration if alteration > 0 else "b" * -alteration)
    return MAJOR[target % 12]


def split_chord(text):
    if text.startswith("*") or text.upper() in {"N.C.", "NC", "N.C"}:
        return None
    wrapped = text.startswith("(") and text.endswith(")")
    token = text[1:-1] if wrapped else text
    root_match = re.match(NOTE, token)
    if not root_match:
        raise ChartError(f"unrecognized chord [{text}]; use letter chords or [*annotation]")
    suffix = token[root_match.end():]
    bass = re.search(rf"/({NOTE})$", suffix)
    quality = suffix[:bass.start()] if bass else suffix
    if not QUALITY.fullmatch(quality) or quality.count("(") != quality.count(")") or quality.count("/9") > 1:
        raise ChartError(f"unsupported chord [{text}]; check its suffix and slash bass")
    return root_match.group(), quality, bass[1] if bass else None, wrapped


def chord(text, before, after, spelling):
    parts = split_chord(text)
    if parts is None:
        return text
    root, quality, bass, wrapped = parts
    out = spell(root, before, after, spelling) + quality
    if bass:
        out += "/" + spell(bass, before, after, spelling)
    return "(" + out + ")" if wrapped else out


def rewrite_line(line, before, after, spelling="key"):
    remainder = BRACKET.sub("", line)
    if "[" in remainder or "]" in remainder:
        raise ChartError("unmatched chord bracket")
    return BRACKET.sub(lambda m: "[" + chord(m[1], before, after, spelling) + "]", line)


@dataclass
class Line:
    raw: str
    kind: str
    value: str = ""


@dataclass
class Song:
    lines: list
    key: Key
    capo: int
    meta: dict

    def part(self, key, capo, spelling):
        output = []
        for line in self.lines:
            if line.kind in {"key", "capo"}:
                continue
            if line.kind == "lyric":
                output.append(rewrite_line(line.raw, self.key, key, spelling))
            elif line.kind in COMMENTS:
                output.append("{" + line.kind + ": " + rewrite_line(line.value, self.key, key, spelling) + "}")
            else:
                output.append(line.raw)
        return "\n".join(["{key: " + str(key) + "}", "{capo: " + str(capo) + "}", *output]) + "\n"


def parse(text, source_key=None):
    lines, meta = [], {}
    active = None
    count = 0
    for number, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        stripped = raw.strip()
        try:
            if stripped.startswith("#") or not stripped:
                lines.append(Line(raw, "blank" if not stripped else "remark"))
                continue
            if not stripped.startswith("{"):
                if "{" in raw or "}" in raw:
                    raise ChartError("inline or incomplete directive")
                rewrite_line(raw, Key("C",""), Key("C",""))
                count += sum(not m[1].startswith("*") and m[1].upper() not in {"NC", "N.C.", "N.C"} for m in BRACKET.finditer(raw))
                lines.append(Line(raw, "lyric"))
                continue
            match = re.fullmatch(r"\{([\w-]+)(?:\s*:\s*(.*?))?\}", stripped)
            if not match:
                raise ChartError("malformed directive")
            kind, value = match[1].lower(), (match[2] or "").strip()
            if kind == "meta":
                fields = value.split(maxsplit=1)
                if len(fields) != 2:
                    raise ChartError("use {meta: key value}")
                kind, value = fields[0].lower(), fields[1]
            kind = ALIASES.get(kind, kind)
            if kind in METADATA:
                if kind in {"key", "capo", "title"} and kind in meta:
                    raise ChartError(f"multiple {kind} directives; split the song at key or capo changes")
                if kind == "key":
                    Key.parse(value)
                if kind == "capo" and (not re.fullmatch(r"[0-9]+", value) or not 0 <= int(value) <= 11):
                    raise ChartError("capo must be an integer from 0 through 11")
                meta[kind] = value
            elif kind.startswith(("start_of_", "end_of_")) and kind.split("_of_")[1] in SECTIONS:
                section = kind.split("_of_")[1]
                if kind.startswith("start_"):
                    if active:
                        raise ChartError(f"close the {active} section first")
                    active = section
                else:
                    if active != section:
                        raise ChartError(f"unmatched {kind}")
                    active = None
            elif kind in COMMENTS:
                rewrite_line(value, Key("C",""), Key("C",""))
            else:
                raise ChartError(f"unsupported directive {{{kind}}}; use a single chart with inline letter chords")
            lines.append(Line(raw, kind, value))
        except ChartError as exc:
            raise ChartError(f"line {number}: {exc}") from exc
    if active:
        raise ChartError(f"unclosed {active} section")
    if not count:
        raise ChartError("no pitched inline chords found; insert [C] immediately before a lyric")
    key_text = meta.get("key") or source_key
    if not key_text:
        raise ChartError("missing {key: ...}; supply --source-key for the written key")
    if meta.get("key") and source_key and Key.parse(source_key) != Key.parse(meta["key"]):
        raise ChartError("--source-key conflicts with the chart key")
    return Song(lines, Key.parse(key_text), int(meta.get("capo", 0)), meta)


def arrange(song, target, transpose, capo, spelling="key"):
    if not 0 <= capo <= 11:
        raise ChartError("target capo must be an integer from 0 through 11")
    concert = Key.parse(target) if target else song.key.shift(song.capo + transpose)
    if concert.mode != song.key.mode:
        raise ChartError("target key must retain the original major/minor mode")
    shape = concert.shift(-capo)
    if spelling in SPELLINGS:
        names = SPELLINGS[spelling]
        concert = Key(names[pitch(concert.tonic)], concert.mode)
        shape = Key(names[pitch(shape.tonic)], shape.mode)
    return song.part(concert, 0, spelling), song.part(shape, capo, spelling)
