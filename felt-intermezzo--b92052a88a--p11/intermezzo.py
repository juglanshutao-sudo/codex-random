"""Offline modal piano. JSON score in, PCM WAV and a preparation chart out."""
import argparse
import json
import math
import re
import sys
import wave
from html import escape
from pathlib import Path

import numpy as np

from export_files import export_set

RATE = 24000
TAIL = 2.8
OPEN = {"material": "open", "strength": 0.0, "x": 0.0}


def pitch(key):
    m = re.fullmatch(r"([A-G])([b#]?)([0-8])", str(key))
    if not m:
        raise ValueError(f"invalid pitch {key!r} (use D4, Eb4, or F#4)")
    semitone = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[m[1]]
    midi = (int(m[3]) + 1) * 12 + semitone + {"": 0, "#": 1, "b": -1}[m[2]]
    if not 21 <= midi <= 108:
        raise ValueError(f"{key} is outside the piano (A0–C8)")
    return midi


def number(x, name, low, high):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise ValueError(f"{name} must be a finite number in [{low}, {high}]")
    return x


def check(score):
    if not isinstance(score, dict) or not isinstance(score.get("title"), str) or not score["title"].strip():
        raise ValueError("score needs a title")
    tempo = number(score["tempo"], "tempo", 30, 240)
    number(score["a4"], "a4", 400, 480)
    states, notes = score["states"], score["notes"]
    if not isinstance(states, list) or not 1 <= len(states) <= 100:
        raise ValueError("provide 1–100 preparation states")
    previous = -1
    for state in states:
        beat = number(state["beat"], "cue beat", 0, 720)
        if (previous < 0 and beat != 0) or beat <= previous:
            raise ValueError("states must start at 0 and strictly increase")
        previous = beat
        if not isinstance(state["cue"], str) or not state["cue"].strip():
            raise ValueError("each state needs a cue name")
        if not isinstance(state["placements"], list):
            raise ValueError("placements must be a list")
        occupied = set()
        for obs in state["placements"]:
            lo, hi = pitch(obs["low"]), pitch(obs["high"])
            keys = set(range(lo, hi + 1))
            if not keys or keys & occupied or obs["material"] not in ("felt", "metal"):
                raise ValueError("use disjoint pitch ranges and felt or metal")
            occupied.update(keys)
            number(obs["strength"], "strength", 0, 1)
            number(obs["x"], "string coordinate", 0, 1)
            if "glide_from" in obs or "glide_beats" in obs:
                number(obs.get("glide_from"), "initial glide coordinate", 0, 1)
                number(obs.get("glide_beats"), "glide beats", 0.04, 24)
    if not isinstance(notes, list) or not 1 <= len(notes) <= 500:
        raise ValueError("provide 1–500 notes")
    end = 0
    for row in notes:
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("notes use [beat, key, held beats, velocity]")
        b, k, h, v = row
        number(b, "note beat", 0, 720)
        pitch(k)
        number(h, "held beats", 0.04, 24)
        number(v, "velocity", 0.01, 1)
        end = max(end, b + h)
    if end * 60 / tempo > 180 or previous > end:
        raise ValueError("score must fit 180 seconds and cues must precede its end")


def contact(state, midi):
    for obs in state["placements"]:
        if pitch(obs["low"]) <= midi <= pitch(obs["high"]):
            return obs
    return OPEN


def spans(states, beat, midi, seconds_per_beat, samples):
    """Half-open sample spans of constant contact, relative to this attack."""
    current = OPEN
    start = 0
    for state in states:
        i = round((state["beat"] - beat) * seconds_per_beat * RATE)
        if i >= samples:
            break
        following = contact(state, midi)
        if "glide_from" in following:
            following = {**following, "origin": i / RATE,
                         "duration": following["glide_beats"] * seconds_per_beat}
        if i > start and following != current:
            yield start, i, current
            start = i
        current = following
    yield start, samples, current


def position_at(material, when):
    if "glide_from" not in material:
        return material["x"]
    progress = np.clip((when - material["origin"]) / material["duration"], 0, 1)
    return material["glide_from"] + progress * (material["x"] - material["glide_from"])


def glide_exposure(material, n, when):
    """Time integral of sin²(pi*n*x(t)) from the start of a linear move."""
    elapsed = np.maximum(when - material["origin"], 0)
    moving = np.minimum(elapsed, material["duration"])
    start = material["glide_from"]
    distance = (material["x"] - start) * moving / material["duration"]
    # Midpoint form stays accurate for short distances, including zero motion.
    varying = moving * .5 * (1 - np.cos(np.pi * n * (2*start + distance))
                              * np.sinc(n * distance))
    stopped = (elapsed - moving) * math.sin(math.pi * n * material["x"]) ** 2
    return varying + stopped


def strike(score, row, bare=False):
    beat, key, held, velocity = row
    midi = pitch(key)
    spb = 60 / score["tempo"]
    hold = held * spb
    f = score["a4"] * 2 ** ((midi - 69) / 12)
    count = math.ceil((hold + TAIL) * RATE)
    t = np.arange(count) / RATE
    segments = list(spans([] if bare else score["states"], beat, midi, spb, count))
    at_attack = segments[0][2]
    dry = np.zeros(count)
    stiff = 0.000065 * 2 ** ((midi - 56) / 36)
    for n in range(1, 15):
        freq = f * n * math.sqrt((1 + stiff * n*n) / (1 + stiff))
        if freq * 1.003 >= RATE * .47:
            break
        amp = math.sin(n * .118 * math.pi) / (.362 * n ** (1.36 - .24 * velocity))
        natural = .74 + .20 * n + .11 * (f / 440) ** .5
        base = natural * t + (5.7 + .22*n) * np.maximum(t - hold, 0)
        integral = 0.0
        for first, last, mat in segments:
            loss = {"open": 0, "felt": 7.2 + .65*n, "metal": 1.3 + .16*n}[mat["material"]]
            if "glide_from" in mat:
                strength = loss * mat["strength"]
                before = glide_exposure(mat, n, first / RATE)
                base[first:last] += integral + strength * (glide_exposure(mat, n, t[first:last]) - before)
                integral += strength * (glide_exposure(mat, n, last / RATE) - before)
            else:
                w = math.sin(math.pi * n * mat["x"]) ** 2 * mat["strength"]
                added = w * loss
                base[first:last] += integral + added * (t[first:last] - first / RATE)
                integral += added * (last - first) / RATE
        phase = 2 * math.pi * freq * t
        # Two unisons, a slow beat, slight stretching of upper partials.
        carrier = .72 * np.sin(phase) + .28 * np.sin(phase * 1.00082)
        dry += amp * np.exp(-base) * carrier
    attack = 1 - np.exp(-t / .0027)
    dry *= attack
    # A quiet original hammer thump is shared by every material.
    dry += .11 * np.sin(2 * math.pi * min(340, 92 + f*.21) * t) * np.exp(-t*83) * attack
    if at_attack["material"] == "metal":
        for n, ratio, level, loss in [(1,2.71,.65,1.72), (2,4.13,.33,2.21), (3,6.34,.18,2.82)]:
            hz = f * ratio
            if hz < RATE * .47:
                w = math.sin(n * math.pi * position_at(at_attack, 0)) ** 2 * at_attack["strength"]
                dry += level * w * (1-np.exp(-t*75)) * np.exp(-loss*t) * np.sin(2*math.pi*hz*t)
    dry *= .36 * velocity ** 1.5
    dry[-240:] *= np.linspace(1, 0, 240)
    pan = np.clip(.48 + (midi-60)*.009, .17, .83) * math.pi/2
    return dry[:, None] * np.array([math.cos(pan), math.sin(pan)])


def render(score, bare=False):
    check(score)
    spb = 60 / score["tempo"]
    end = max(b+h for b,k,h,v in score["notes"]) * spb + TAIL + .08
    mix = np.zeros((math.ceil(end*RATE), 2))
    for row in score["notes"]:
        i = round(row[0]*spb*RATE)
        voice = strike(score, row, bare)
        mix[i:i+len(voice)] += voice
    room = mix.copy()
    for delay, level in [(17,.092), (31,.061), (59,.034)]:
        i = round(delay * .001 * RATE)
        room[i:] += level * mix[:-i, ::-1]
    # Fixed transfer preserves gain comparisons between prepared and bare tracks.
    hot = np.abs(room) > .82
    room[hot] = np.sign(room[hot])*(.82+.17*np.tanh((np.abs(room[hot])-.82)/.17))
    return room


def write_wav(path, signal):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(np.rint(signal * 32767).astype("<i2").tobytes())


def chart(score, is_bare=False):
    states = score["states"] if not is_bare else [{"beat":0,"cue":"Open throughout","placements":[]}]
    y = 176
    parts = []
    def txt(x, y, s, size=17, colour="#253f3c", bold=False, font="sans-serif"):
        weight = "bold" if bold else "normal"
        parts.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{colour}">{escape(str(s))}</text>')
    txt(38,39,"SOUNDING LENGTH    /    PREPARATION SCORE",14,bold=True)
    txt(36,94,score["title"],48,bold=True,font="serif")
    txt(38,126,f'Quarter = {score["tempo"]}     •     A4 = {score["a4"]} Hz     •     x measured from bridge / speaking length',17)
    for state in states:
        seconds = state["beat"] * 60 / score["tempo"]
        txt(38,y,f"{seconds:05.2f} s",23,bold=True)
        txt(162,y,state["cue"],22,bold=True)
        txt(38,y+23,f'beat {state["beat"]:g}',14)
        y += 32
        for obs in state["placements"] or [None]:
            col = "#a34729" if obs and obs["material"] == "metal" else "#216960"
            txt(162,y,obs["low"]+"–"+obs["high"] if obs else "All strings",17)
            parts.append(f'<path d="M 320 {y-6} h 255" stroke="#7d8d85" stroke-width="2"/>')
            for x in [320,447.5,575]:
                parts.append(f'<path d="M {x} {y-10} v 8" stroke="#7d8d85"/>')
            if obs:
                x = 320 + 255*obs["x"]
                if obs["material"] == "felt":
                    parts.append(f'<rect x="{x-9}" y="{y-11}" width="18" height="10" fill="{col}"/>')
                else:
                    parts.append(f'<circle cx="{x}" cy="{y-6}" r="6" fill="#f7f4ea" stroke="{col}" stroke-width="3"/>')
                if "glide_from" in obs:
                    x0 = 320 + 255*obs["glide_from"]
                    parts.append(f'<circle cx="{x0}" cy="{y-6}" r="4" fill="#f7f4ea" stroke="{col}"/>')
                    parts.append(f'<path d="M {x0} {y-6} H {x}" stroke="{col}" stroke-width="3"/>')
                    txt(608,y,f'{obs["material"]}   x {obs["glide_from"]:.2f} → {obs["x"]:.2f}',17,col)
                    y += 20
                    txt(608,y,f'Sweep {obs["glide_beats"]*60/score["tempo"]:.2f} s   ·   strength {obs["strength"]:.2f}',15,col)
                else:
                    txt(608,y,f'{obs["material"]}   x {obs["x"]:.2f}   strength {obs["strength"]:.2f}',17,col)
            else:
                txt(608,y,"open",17)
            y += 27
        parts.append(f'<path d="M38 {y-9} h 898" stroke="#c5c9b9"/>')
        y += 26
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="980" height="{y+1}" viewBox="0 0 980 {y+1}"><rect width="100%" height="100%" fill="#f7f4ea"/>'+''.join(parts)+'</svg>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("wav", type=Path)
    parser.add_argument("--bare", action="store_true", help="remove every preparation")
    parser.add_argument("--chart", type=Path, help="write a companion SVG from the same score")
    args = parser.parse_args()
    try:
        destinations = {"wav": args.wav}
        if args.chart:
            destinations["chart"] = args.chart
        score = json.loads(args.score.read_text(encoding="utf-8"))
        with export_set(destinations, inputs=[args.score]) as files:
            audio = render(score, args.bare)
            write_wav(files["wav"], audio)
            if args.chart:
                files["chart"].write_text(chart(score, args.bare), encoding="utf-8")
        print(f"{args.wav}: {len(audio)/RATE:.3f} s, stereo {RATE} Hz, peak {np.abs(audio).max():.5f}")
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        parser.exit(2, f"Cannot render: {exc}\n")


if __name__ == "__main__":
    main()
