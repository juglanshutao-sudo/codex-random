"""After Backspace. Every line and its timing are original to this piece."""
from dataclasses import asdict, dataclass

DURATION = 96
WIDTH = 24
BELL = 19
SECTIONS = ((0, "装纸"), (24, "复写"), (49, "行末"), (75, "余白"))
# Inter-strike pulse and accent cycles, written in tenths of a second and linear gain.
GESTURES = {
    "reach": ((4, 4.5, 1.8, 1.5, 2.1, 5.8, 2.2), (.95, .73, .62, .59, .80, .99, .70)),
    "copy": ((2, 1.4, 1.6, 4.7, 2.5, 3, 2.3), (.70, .55, .49, .89, .80, .67, .61)),
    "hesitate": ((5.5, 2.3, 2.6, 6.2, 4.8), (.82, .61, .75, .53, .92)),
    "fray": ((1.4, 1.5, 3.8, 2.7, 2), (.85, .65, .72, .98, .58)),
}
# Underscores denote ordinary spaces; < backspace moves the carriage without erasing ink.
LINES = (
    (1.45, "A_LAMP_ACROSS_THE_RIVER", "reach", .95),
    (11.20, "SOMEONE_LEFT_IT_ON", "hesitate", .88),
    (24.65, "A_LAMP_ACROSS_THE_RIVER", "copy", .88),
    (34.45, "IT_WAS_LIT<<<OUT", "hesitate", .90),
    (44.0, "INK_UNDER_INK", "fray", .77),
    (49.85, "THE_LIGHT_STAYS", "fray", .90),
    (54.30, "<<<<<WAITS", "hesitate", .85),
    (61.10, "<<<<<FADES", "fray", .70),
    (68.20, "<<<<<HOLDS", "copy", .64),
)
ACTIONS = ((.18, "load", .85), (9.65, "return", .92), (21.7, "return", .90),
           (32.4, "return", .88), (42.5, "return", .72), (48.0, "return", .80),
           (73.45, "lift", .82), (92.3, "return", .45))
# Memory fader marks: mark the two ink strokes that need air in the final word.
# (physical strike time, attenuation in dB). The score and mechanics stay untouched.
INK_ACCENTS = ((69.72, 7.0), (70.29, 8.5))

# Source times always refer to the dry recording of the first passage.
# dest, source in, source out, speed (negative = reversed), level, cutoff Hz, pan, fade-out
COPIES = (
    (26.50, 1.34, 8.98, .82, .62, 2500, -.52, .16),
    (36.10, 2.50, 8.98, -.74, .22, 1750, .53, .52),
    (45.40, 1.34, 4.92, .78, .37, 2100, -.34, .38),
    (49.40, 1.34, 8.98, .72, .60, 1850, .57, .45),
    (56.80, 1.34, 8.98, -.54, .50, 1540, -.65, 1.2),
    (64.50, 1.34, 8.98, .43, .75, 1300, .35, 1.6),
    (76.00, 1.34, 8.98, .40, .91, 1070, -.35, 1.8),
    (82.50, 1.34, 4.10, -.35, .56, 780, .52, 1.1),
    # The last R, its intervening rest and the complete first carriage travel.
    # A right-side answer to the slow page, before the final real empty return.
    (87.20, 8.66, 11.08, .75, .96, 3300, .80, .13),
)

@dataclass(frozen=True)
class Event:
    time: float
    action: str
    character: str
    before: int
    after: int
    line: int
    gain: float

def compose(lines=LINES, actions=ACTIONS):
    instructions = [(t, kind, "", gain) for t, kind, gain in actions]
    for start, script, gesture, strength in lines:
        gaps, accents = GESTURES[gesture]
        t = start
        for i, char in enumerate(script):
            kind = {"_": "space", "<": "back"}.get(char, "key")
            instructions.append((round(t, 4), kind, char, round(strength * accents[i % len(accents)], 4)))
            t += gaps[i % len(gaps)] / 10 * (1.35 if char == "_" else 1)
    col = 0
    line = 1
    loaded = False
    bell_rang = False
    events = []
    for t, action, char, gain in sorted(instructions):
        old = col
        if action == "load":
            loaded = True
        elif action == "lift":
            loaded = False
        elif action == "return":
            col = 0
            bell_rang = False
        elif action in ("key", "space", "back"):
            if not loaded:
                raise ValueError(f"No paper at {t}")
            col += -1 if action == "back" else 1
            if not 0 <= col <= WIDTH:
                raise ValueError(f"Carriage beyond its stop at {t}")
        events.append(Event(t, action, char, old, col, line, gain))
        if action == "return" and loaded:
            line += 1
        if action in ("key", "space") and col >= BELL and not bell_rang:
            events.append(Event(round(t + .037, 4), "bell", "", col, col, line, .58))
            bell_rang = True
    return sorted(events, key=lambda e: e.time)

def page(events):
    rows = {}
    for e in events:
        if e.action == "key":
            cells = rows.setdefault(e.line, {})
            cells.setdefault(e.before, []).append(e.character)
    return {line: {"top": "".join(cells[c][-1] if c in cells else " " for c in range(max(cells)+1)),
                   "overstrikes": {c: "".join(chars) for c, chars in cells.items() if len(chars) > 1}}
            for line,cells in rows.items()}

if __name__ == "__main__":
    import json
    print(json.dumps(page(compose()), indent=2))
