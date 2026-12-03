"""Score in 16-position lines. One pulse is a slot of the typewriter carriage."""
from dataclasses import dataclass, asdict
import random

SEED = 41017
RATE = 24000
A_TAPS = (0, 3, 6, 8, 10, 14)
B_TAPS = (2, 5, 7, 11, 13)
A_WORDS = '请把窗留一线'
B_WORDS = '我看见灯了'
A_ACCENTS = (1.0, .73, .81, .95, .60, .90)
B_ACCENTS = (.75, .92, .64, 1., .71)
# slot time, MIDI anchors for two hands, melodic contour: close (0) or open (1).
FIRST = [(.265,62,63,0), (.253,62,63,0), (.245,62,64,0), (.234,62,64,0),
         (.211,60,65,0), (.184,57,67,1)]
SECOND = [(.153,55,67,1), (.135,53,69,1), (.127,50,70,1), (.121,50,70,1),
          (.117,50,70,1), (.117,50,70,1), (.117,50,70,1), (.117,50,70,1),
          (.113,48,72,1), (.111,48,72,1), (.108,50,74,1), (.108,50,74,1),
          (.125,53,72,1), (.139,55,69,1)]
THIRD = [(.153,55,69,1), (.171,57,67,1), (.190,60,65,0), (.213,62,64,0),
         (.234,62,63,0), (.246,62,62,0), (.270,62,62,0)]

@dataclass
class Event:
    second: float
    act: int
    bar: int
    slot: int
    hand: str
    action: str
    word: str
    midi: int
    touch: float
    seed: int

def compose():
    events, acts, bars = [], [], []
    wrist = random.Random(SEED)
    def add(t, act, bar, slot, hand, action, word, midi, force):
        events.append(Event(round(t, 6), act, bar, slot, hand, action, word,
                            midi, round(force, 4), wrist.getrandbits(30)))

    t = .72
    add(.13, 1, 0, -1, 'room', 'sheet', '装纸', 0, .59)
    for act, lines in enumerate((FIRST, SECOND, THIRD), 1):
        start = 0 if act == 1 else t - .32
        for bar, (step, a, b, spread) in enumerate(lines, 1):
            bars.append(dict(act=act, bar=bar, start=round(t, 6), slot_s=step))
            if act == 3 and bar >= 6:
                # Carbon copy. The same four strokes now occupy both staves.
                for slot, note, word, loud in zip((0,3,6,12), (0,3,2,0), '留一盏灯', (.93,.73,.82,1)):
                    if bar == 7 and slot not in (0,12):
                        continue
                    for hand in ('A','B'):
                        add(t + slot*step, act, bar, slot, hand, 'key', word,
                            a + note, loud * (.78 if hand == 'A' else .63))
            else:
                for hand, positions, words, accents, anchor, contour in (
                    ('A', A_TAPS, A_WORDS, A_ACCENTS, a, (0, 2, 3, -2, 0, -5) if spread else (0,0,2,0,-1,0)),
                    ('B', B_TAPS, B_WORDS, B_ACCENTS, b, (5, 2, 3, 0, -2) if spread else (0,2,0,1,0))):
                    for i, slot in enumerate(positions):
                        # An opening with half a line, a held breath, then a reply.
                        if act == 1 and ((bar == 1 and hand == 'B') or
                                         (bar == 2 and hand == 'B' and i < 3)):
                            continue
                        if act == 2 and ((bar == 8 and slot > 9) or
                                         (bar == 9 and hand == 'A' and slot < 6) or
                                         (bar == 14 and slot > 8)):
                            continue
                        rubato = wrist.uniform(-.003, .003) + (.0024 if slot % 2 else 0)
                        dynamic = (.87 if act == 1 else 1.) * (.88 + .12 * bar / len(lines))
                        add(t + slot*step + rubato, act, bar, slot, hand, 'key', words[i],
                            anchor + contour[i], accents[i] * dynamic * wrist.uniform(.955, 1.045))
            if (act,bar) in ((1,3),(1,6),(2,8),(2,14),(3,5)):
                add(t + 15.05*step, act, bar, 15, 'room', 'bell', '行末', 86, .64)
            t += step*16
            if (act,bar) in ((1,6),(2,14)):
                add(t + .10, act, bar, -1, 'room', 'return', '回车', 0, .66)
                t += 1.34
            if (act,bar) == (2,8):
                t += .69
        acts.append(dict(act=act, start=round(start, 6)))
    add(t - .13, 3, 7, -1, 'room', 'sheet', '抽纸', 0, .62)
    duration = round(t + .82, 6)
    for idx, act in enumerate(acts):
        act['end'] = acts[idx + 1]['start'] if idx < 2 else duration
    listen_start = next(bar['start'] for bar in bars if (bar['act'], bar['bar']) == (2,4)) - .035
    listen_end = next(bar['start'] for bar in bars if (bar['act'], bar['bar']) == (2,8)) - .035
    info = dict(duration=duration, rate=RATE, acts=acts, bars=bars,
                focus=dict(start=round(listen_start,6), end=round(listen_end,6)))
    return sorted(events, key=lambda e: e.second), info
