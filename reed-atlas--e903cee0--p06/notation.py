"""The monophonic ABC vocabulary accepted by Reed Atlas. Durations are whole notes."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
import re


class ScoreError(ValueError):
    pass


@dataclass(frozen=True)
class Note:
    pitch: int | None
    label: str
    duration: F
    location: str

    @property
    def fingers(self):
        if self.pitch is None:
            return "rest"
        low = ("111111", "11111h", "111110", "1111h0", "111100", "111000",
               "11h000", "110000", "1h0000", "100000", "011000", "000000")
        i = self.pitch - 62
        if i == 12:
            return "011111"
        if i == 22:
            return "h00000"
        return low[i % 12]


@dataclass(frozen=True)
class Score:
    title: str
    key: str
    meter: tuple[int, int]
    pulse: F
    bpm: int
    bars: list[list[Note]]
    pickup_shift: F = F(0)
    first_bar: int = 1
    passes: int = 1
    practice: bool = False


NATURAL = dict(zip("CDEFGAB", (60, 62, 64, 65, 67, 69, 71)))
KEYS = {"C": ("C major", ""), "G": ("G major", "F"), "D": ("D major", "FC"),
        "A": ("A major", "FCG"), "Em": ("E minor", "F"), "Bm": ("B minor", "FC"),
        "Am": ("A minor", ""), "Ddor": ("D Dorian", ""), "Edor": ("E Dorian", "FC"),
        "Ador": ("A Dorian", "F"), "Dmix": ("D Mixolydian", "F"),
        "Amix": ("A Mixolydian", "FC")}
NOTE = re.compile(r"([=_^]?)([A-Ga-gz])([,']*)([0-9]*(?:/+[0-9]*)?)")


def stop(where, message):
    raise ScoreError(f"{where}: {message}")


def fraction(value, where):
    if not re.fullmatch(r"[1-9][0-9]{0,2}(?:/[1-9][0-9]{0,2})?", value):
        stop(where, "expected a positive fraction, e.g. 1/8")
    return F(value)


def note_length(token, where):
    top, slash, tail = token.partition("/")
    if len(top) > 3 or len(tail) > 8:
        stop(where, "note length exceeds supported precision")
    n = int(top or "1")
    if not slash:
        denom = 1
    elif not tail or set(tail) == {"/"}:
        denom = 2 ** (1 + len(tail))
    elif tail.isdecimal() and len(tail) <= 3:
        denom = int(tail)
    else:
        stop(where, "use /2, // or a ratio such as 3/2")
    if denom == 0:
        stop(where, "zero denominator")
    if not n:
        stop(where, "zero duration")
    return F(n, denom)


def read_headers(text):
    headers, music = {}, []
    for row, raw in enumerate(text.splitlines(), 1):
        if raw.lstrip().startswith("%%"):
            stop(f"line {row}", "ABC directives are unsupported")
        line = raw.partition("%")[0].rstrip()
        if not line.strip():
            continue
        field = re.fullmatch(r"\s*([A-Za-z]):(.*)", line)
        if not field:
            music.append((row, line))
            continue
        name, value = field.group(1), field.group(2).strip()
        where = f"line {row}"
        if music:
            stop(where, "a single tune with headers before the melody is required")
        if name not in ("X", "T", "M", "L", "Q", "K"):
            stop(where, f"unsupported header {name}")
        if name in headers:
            stop(where, f"duplicate {name} field")
        if not value or any(ord(c) < 32 for c in value):
            stop(where, f"empty or nonprintable {name} field")
        headers[name] = value
    return headers, music


def parse_score(text):
    headers, music = read_headers(text)
    title = headers.get("T", "Untitled melody")
    if len(title) > 80:
        stop("T", "use a title of at most 80 characters")
    meter = {"C": "4/4", "C|": "2/2"}.get(headers.get("M"), headers.get("M", ""))
    match = re.fullmatch(r"([1-9][0-9]?)/(1|2|4|8|16|32)", meter)
    if not match or int(match[1]) > 32:
        stop("M", "supply a meter such as 6/8 (numerator 1–32, denominator 1–32, power of two)")
    meter_pair = int(match[1]), int(match[2])
    bar_length = F(*meter_pair)
    unit = fraction(headers["L"], "L") if "L" in headers else F(1, 16 if bar_length < F(3,4) else 8)
    tempo = re.fullmatch(r"(\d{1,3}/\d{1,3})\s*=\s*([1-9]\d{0,2})", headers.get("Q", "1/4=96"))
    if not tempo:
        stop("Q", "supply a tempo such as 1/4=96 or 3/8=68")
    pulse, bpm = fraction(tempo[1], "Q"), int(tempo[2])
    if not 1 <= round(60_000_000 / (4*pulse*bpm)) <= 0xffffff:
        stop("Q", "tempo outside MIDI range")
    key = re.sub(r"\s+", "", headers.get("K","")).lower()
    key = re.sub(r"(major|maj)$", "", key)
    key = re.sub(r"(minor|min)$", "m", key)
    key = key.replace("dorian", "dor").replace("mixolydian", "mix").capitalize()
    if key not in KEYS:
        stop("K", "supported keys: " + ", ".join(KEYS))
    key_name, sharps = KEYS[key]
    bars, bar, alterations = [], [], {}
    pending = None
    for row, line in music:
        pos = 0
        while pos < len(line):
            token = line[pos]
            where = f"line {row}, column {pos+1}"
            if token.isspace():
                pos += 1
                continue
            if line.startswith(("|:", ":|", "::"), pos):
                stop(where, "written repeats are unsupported; write both passes")
            if token == "|":
                if pending:
                    stop(where, "broken rhythm needs a second note before the barline")
                length = 2 if line.startswith(("||", "|]"), pos) else 1
                if bar:
                    bars.append(bar)
                    bar, alterations = [], {}
                elif bars or pos != len(line)-len(line.lstrip()):
                    stop(where, "empty bar")
                pos += length
                continue
            if token in "<>":
                seq = re.match(re.escape(token) + "+", line[pos:])[0]
                if not bar or pending or len(seq)>3:
                    stop(where, "broken rhythm needs two equal written lengths and at most three markers")
                pending = (seq, where)
                pos += len(seq)
                continue
            m = NOTE.match(line,pos)
            if not m:
                stop(where, f"unsupported notation {line[pos:pos+7]!r}")
            accidental, letter, octave, length = m.groups()
            duration = unit * note_length(length, where)
            if letter == "z":
                if accidental or octave:
                    stop(where, "a rest cannot carry a pitch modifier")
                note = Note(None,"rest",duration,where)
            else:
                name = letter.upper()
                if "," in octave and "'" in octave:
                    stop(where, "mixed octave marks")
                if accidental:
                    alterations[name] = {"=":0,"_":-1,"^":1}[accidental]
                offset = alterations.get(name, int(name in sharps))
                pitch = NATURAL[name] + 12*(letter.islower()+octave.count("'")-octave.count(",")) + offset
                if not 62 <= pitch <= 85:
                    stop(where, "pitch outside written D4–C♯6 range for this whistle")
                label = name + {-1:"♭",0:"",1:"♯"}[offset]
                note = Note(pitch,label,duration,where)
            if pending:
                seq, at = pending
                previous = bar[-1]
                if previous.duration != duration:
                    stop(at, "broken rhythm requires equal written lengths")
                short = F(1, 2**len(seq))
                left, right = (2-short, short) if seq[0]==">" else (short,2-short)
                bar[-1] = replace(previous, duration=duration*left)
                note = replace(note, duration=duration*right)
                pending = None
            bar.append(note)
            pos = m.end()
    if pending:
        stop(pending[1], "dangling broken rhythm")
    if bar:
        bars.append(bar)
    if not bars:
        stop("melody", "no notes or rests")
    lengths = [sum(n.duration for n in bar) for bar in bars]
    pickup = len(bars)>1 and lengths[0]+lengths[-1]==bar_length
    for i,(bar,actual) in enumerate(zip(bars,lengths)):
        if actual!=bar_length and not (pickup and i in (0,len(bars)-1)):
            stop(bar[0].location, f"bar {i+1} has {actual} whole notes; expected {bar_length}")
    return Score(title,key_name,meter_pair,pulse,bpm,bars,bar_length-lengths[0] if pickup else F(0))
