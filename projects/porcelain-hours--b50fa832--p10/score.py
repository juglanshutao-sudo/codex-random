"""Porcelain Hours. A performance is a list of strikes, in absolute seconds."""
import csv
from dataclasses import astuple, dataclass, fields
import math
from pathlib import Path
import random

from outputs import staged

DURATION = 244
SECTIONS = ((0, 72, "I. An empty place"), (72, 168, "II. Turning wheel"),
            (168, DURATION, "III. The last vessel"))
BOWLS = ("Moon", "Foot", "Celadon", "Lip", "Cobalt", "Crackle")
MOTIF = (62, 69, 65, 64, 62)
ATTACKS = (0, 1.8, 2.4, 4.8, 7.2)


@dataclass(frozen=True)
class Strike:
    sec: float
    bowl: str
    midi: int
    strength: float
    touch: str
    phrase: str


def compose(seed):
    rng = random.Random(seed)
    events = []

    def play(sec, bowl, midi, strength, touch, phrase, loose=False):
        if loose:
            sec += rng.uniform(-.035, .035)
            strength *= rng.uniform(.88, 1.06)
        events.append(Strike(round(sec, 4), bowl, midi, round(strength, 4), touch, phrase))

    def subject(start, transposition, bowl, scale, count, phrase, velocity, final=False):
        for j in range(count):
            touch = "held" if final and j == count-1 else "felt"
            play(start + ATTACKS[j]*scale, bowl, MOTIF[j]+transposition,
                 velocity * (1, .84, .70, .80, .90)[j], touch, phrase)

    # Two octave knocks and an unfinished four-attack answer, all on one vessel.
    for t, v in ((.45, .57), (1.25, .39)):
        play(t, "Moon", 50, v, "knuckle", "invitation")
    subject(3, 0, "Moon", 1, 4, "unanswered", .80)

    # Five twelve-second breaths. The answering pair travels toward the right.
    for j, (bowl, shift) in enumerate(zip(
            ("Moon", "Celadon", "Moon", "Celadon", "Moon"), (0, 0, 5, -2, 0))):
        start = 12 + 12*j
        subject(start + .8, shift, bowl, (1.2, 1, .85, 1.18, .93)[j],
                (3, 4, 3, 4, 4)[j], "passing subject", .58 + j*.05)
        play(start + 8.5, "Foot", (38, 38, 43, 36, 38)[j], .60, "felt", "pedal", True)
        if j > 0:
            echo = rng.choice((.5, 1.25, 2.0))
            play(start + 8.5 + echo, "Lip", MOTIF[j]+shift, .38, "rim", "reflection", True)
        if j >= 3:
            play(start + 10.6, "Cobalt", 57+shift, .46, "felt", "upbeat", True)

    # Eight wheel turns. Each has a written bass/harmony and its own rotation.
    # The three groups are: foot on a pedal; line split between two seats;
    # interlocked rim strokes and an answering alto. Each yields to the others.
    centers = (0, 0, 5, -2, 3, 5, 0, -5)
    top = (0, 7, 3, 2, 0, -2, 5, 3)
    line_pulses = (0, 3, 4, 8, 12, 15, 18, 20)
    rim_pulses = (1, 6, 10, 13, 17, 22)
    for j, shift in enumerate(centers):
        start = 72 + 12*j
        rotate = (0, 0, 1, 2, 3, 1, 0, 0)[j]
        bass = 38 + shift
        for p in ((0, 6) if j in (0, 7) else (0, 4.5, 8)):
            play(start + p + .15, "Foot", bass, .78, "knuckle", "turn pedal", True)
        lift = (0, .04, .10, .14, .18, .14, .09, -.03)[j]
        for k, pulse in enumerate(line_pulses):
            seat = "Moon" if (k+j//2)%4 in (0, 1, 2) else "Celadon"
            play(start + .35 + pulse*.5, seat, 62+shift+top[(k+rotate)%8],
                 .67+lift - .06*(k%3), "felt", "wheel melody", True)
        # A seed chooses one of two composed counter-rhythms per turn.
        reverse = rng.choice((False, True))
        for k, pulse in enumerate(rim_pulses[:3 if j in (0, 7) else 6]):
            offset = .5 if reverse and k in (1, 3, 5) else 0
            play(start + .35 + pulse*.5 + offset, "Lip" if k%2==0 else "Crackle",
                 69+shift+(0, 3, -2, 0, -5, -2)[k], .40+lift, "rim", "rim braid", True)
        if j:
            for k, pos in enumerate((2.62, 6.62, 9.62)):
                play(start+pos, "Cobalt", 50+shift+(7, 3, 2)[(k+j)%3], .58+lift,
                     "felt", "under-voice", True)
        if j in (2, 3, 4, 5, 6):
            choice = rng.choice(((4.48, 4.73), (7.48, 7.73), (10.48, 10.73)))
            for k, pos in enumerate(choice):
                play(start+pos, "Crackle", 74+shift+(2 if k==0 else 0), .37+lift,
                     "edge", "turn ornament", True)

    # A written hocket slowly comes apart. Successive phrases lose players.
    for j, (start, shift, space) in enumerate(((168, 0, .95), (180, -2, 1.1),
                                               (193, -5, 1.25), (206, -7, 1.34))):
        seats = (("Celadon", "Lip", "Moon", "Crackle"), ("Cobalt", "Moon", "Lip", "Celadon"),
                 ("Cobalt", "Moon", "Celadon", "Moon"), ("Cobalt",)*4)[j]
        for k, seat in enumerate(seats):
            play(start+.7+ATTACKS[k]*space, seat, MOTIF[k]+shift,
                 (.75-.06*j)*(1-.06*k), "felt", "unthreading")
        if j < 3:
            play(start + 7.8, "Foot", (43, 45, 38)[j], .55-j*.05, "felt", "farewell")
    play(217.0, "Cobalt", 43, .38, "knuckle", "remembered knocks")
    play(218.2, "Cobalt", 43, .26, "knuckle", "remembered knocks")
    subject(220, -7, "Cobalt", 1.25, 5, "completed", .73, final=True)
    return sorted(events, key=lambda e: e.sec)


COLUMNS = [field.name for field in fields(Strike)]


def write_score(path, events):
    with staged(path) as temporary, temporary.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(astuple(e) for e in events)


def read_score(path):
    events = []
    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != COLUMNS:
            raise ValueError("score header must be " + ",".join(COLUMNS))
        for line, row in enumerate(reader, 2):
            try:
                event = Strike(float(row["sec"]), row["bowl"], int(row["midi"]),
                               float(row["strength"]), row["touch"], row["phrase"])
                if not (0 <= event.sec < DURATION and event.bowl in BOWLS and
                        24 <= event.midi <= 96 and math.isfinite(event.strength) and
                        0 < event.strength <= 1.2 and event.touch in
                        ("knuckle", "rim", "edge", "felt", "held") and event.phrase):
                    raise ValueError()
                if events and events[-1].sec > event.sec:
                    raise ValueError()
            except (ValueError, TypeError, KeyError) as exc:
                raise ValueError(f"invalid or out-of-order strike on line {line}") from exc
            events.append(event)
    if not events:
        raise ValueError("empty score")
    return events
