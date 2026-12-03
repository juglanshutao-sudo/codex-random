"""Generate the print proof, GABC and practice audio from one selected underlay."""
from array import array
from html import escape
from functools import lru_cache
from io import BytesIO
import math
from pathlib import Path
import re
import sys
import unicodedata
import wave

from underlay import HALVES, require


def gabc(title, rows):
    lines = []
    for half in HALVES:
        words = []
        for row in rows[half]:
            if row["word"] == len(words) + 1:
                words.append("")
            words[-1] += f'{row["text"]}({row["notes"]})'
        lines.append(" ".join(words))
    return f"name: {title};\n%%\n(c4) {lines[0]} (;)\n{lines[1]} (::)\n"


def readback(text):
    """Read only our constrained GABC dialect, consuming the entire piece."""
    match = re.fullmatch(r"name: ([^;\n]+);\n%%\n\(c4\) (.+) \(;\)\n(.+) \(::\)\n", text)
    require(match is not None, "GABC: missing expected title, clef or half-verse boundary")
    result = {}
    for h, line in zip(HALVES, match.groups()[1:]):
        values = []
        for index, word in enumerate(line.split(" "), 1):
            tokens = re.findall(r"([^()\s]+)\(([a-m]{1,4})\)", word)
            require(tokens and "".join(f"{t}({p})" for t,p in tokens) == word, f"GABC: bad underlay in {word!r}")
            values.extend((index, t, p) for t,p in tokens)
        result[h] = values
    return match.group(1), result


INK = "#272c2a"
GREEN = "#176054"
SIENNA = "#98402c"
GOLD = "#83580c"
MUTED = "#52605a"
COLOR = {"accent": SIENNA, "preparation": GOLD, "intonation": GREEN, "tenor": INK, "tail": MUTED}
SHORT = {"accent":"ACCENT", "preparation":"PREP", "intonation":"INTONE", "tenor":"RECITE", "tail":"TAIL"}


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 0 if unicodedata.combining(c) else 1 for c in text)


def row_lines(rows):
    batch, used = [], 0
    for i, row in enumerate(rows):
        continuation = i + 1 < len(rows) and rows[i+1]["word"] == row["word"]
        lyric = row["text"] + ("-" if continuation else "")
        size = max(67, width(lyric)*15 + 14, len(row["notes"])*15 + 16)
        if used + size > 922 and batch:
            yield batch
            batch, used = [], 0
        batch.append((row, lyric, size))
        used += size
    if batch:
        yield batch


def proof(title, tone, rows):
    objects = []
    def t(x,y,s,sz=13,color=INK,kind="sans-serif",extra=""):
        objects.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{kind}" font-size="{sz}" {extra}>{escape(str(s))}</text>')
    def ln(x1,y1,x2,y2,color,sw=1):
        objects.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"/>')
    t(50,42,"PSALM POINTER   /   CANTOR’S COPY", 13, GREEN, extra='font-weight="bold" letter-spacing="2"')
    title_size = min(44, 1560/max(1,width(title)))
    t(48,99,title,round(title_size,1),INK,"serif")
    t(50,130,tone + "   ·   C clef, upper line   ·   one cluster per syllable",15,MUTED)
    ln(50,155,1050,155,GREEN,2)
    y = 192
    for half, caption in zip(HALVES, ("MEDIANT  /  breathe", "TERMINATION  /  close")):
        t(50,y,caption,14,GREEN,extra='font-weight="bold" letter-spacing="1.5"')
        groups = list(row_lines(rows[half]))
        for line_idx, batch in enumerate(groups):
            top = y + 43
            start = 98
            span = sum(w for _,_,w in batch)
            right = start + span + 12
            for k in range(4):
                ln(56,top+12*k,right,top+12*k,"#aa8980",1.2)
            # Stylized do clef brackets the top line.
            ln(65,top-7,65,top+7,INK,4)
            ln(65,top-6,75,top-6,INK,4)
            ln(65,top+6,75,top+6,INK,4)
            for row, lyric, w in batch:
                center = start + w/2
                pitches = row["notes"]
                prev = None
                for j, p in enumerate(pitches):
                    x = center + (j-(len(pitches)-1)/2)*12
                    py = top + (ord("j")-ord(p))*6
                    for ledger in ([top-12] if p >= 'l' else [top+48] if p <= 'b' else []):
                        ln(x-9,ledger,x+9,ledger,INK)
                    if prev is not None:
                        ln(prev[0]+4,prev[1],x-4,py,COLOR[row["role"]],2)
                    objects.append(f'<rect x="{x-4.5}" y="{py-4}" width="9" height="8" fill="{COLOR[row["role"]]}"/>')
                    prev = (x,py)
                t(center,top+78,lyric,21,COLOR[row["role"]],"serif",'text-anchor="middle"')
                t(center,top+99,SHORT[row["role"]],10,COLOR[row["role"]],extra='text-anchor="middle" letter-spacing="0.6"')
                start += w
            if line_idx+1 == len(groups):
                if half == "mediant":
                    ln(right-2,top+8,right-2,top+29,INK,2)
                else:
                    for x in (right-5,right):
                        ln(x,top,x,top+36,INK,2)
            y += 158
        y += 15
    ln(50,y-4,1050,y-4,"#c3cbc3")
    t(50,y+23,"Sing each note group on the syllable beneath it. A trailing hyphen joins the next syllable to this word.",15,MUTED)
    t(50,y+48,"Practice audio sets upper-line C to C5. The pause between halves is for breath.",15,MUTED)
    height = y+75
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="{height}" viewBox="0 0 1100 {height}">'
            f'<title>{escape(title)} — rehearsal score</title><rect width="1100" height="{height}" fill="#fbf9f1"/>'
            + "\n".join(objects) + "</svg>\n")


# GABC c4 top-line j = C5 at this rehearsal pitch, d = D4 on the bottom line.
MIDI = dict(zip("abcdefghijklm", (57,59,60,62,64,65,67,69,71,72,74,76,77)))
RATE = 16000


@lru_cache(maxsize=128)
def note_samples(midi, length):
    f = 440 * 2**((midi-69)/12)
    samples = array("h")
    for i in range(length):
        x = 2*math.pi*f*i/RATE
        gain = min(1, i/(.016*RATE), (length-i)/(.043*RATE))
        samples.append(round(9000*gain*(math.sin(x)+.28*math.sin(2*x)+.15*math.sin(3*x))))
    return samples


def note_length(role, speed_percent=100):
    duration = .34 if role == "accent" else .27
    return round(duration*RATE*100/speed_percent)


def wave_bytes(samples):
    if sys.byteorder != "little":
        samples.byteswap()
    stream = BytesIO()
    with wave.open(stream, "wb") as output:
        output.setparams((1,2,RATE,0,"NONE","not compressed"))
        output.writeframes(samples.tobytes())
    return stream.getvalue()


def audio_bytes(rows):
    samples = array("h")
    for h in HALVES:
        for row in rows[h]:
            for p in row["notes"]:
                samples.extend(note_samples(MIDI[p],note_length(row["role"])))
            samples.extend([0]*round(.035*RATE))
        samples.extend([0]*round((.46 if h=="mediant" else .22)*RATE))
    return wave_bytes(samples)
