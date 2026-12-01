"""Validated score, downbeat convention and the single timed performance ledger."""
from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
import json
from math import lcm
from pathlib import Path

PPQ = 480
PROGRAM = {"felt": 11, "bass": 33, "glass": 10, "reed": 71, "wood": 115}
CHANNELS = [ch for ch in range(16) if ch != 9]


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in {low}..{high}")
    return value


def fields(obj, required, name, optional=()):
    if not isinstance(obj, dict):
        raise ValueError(f"{name} must be an object")
    missing, extra = set(required) - obj.keys(), obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"{name}: missing {sorted(missing)}, unknown {sorted(extra)}")


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate field {k}")
        result[k] = v
    return result


def name_field(value, field):
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or value != value.strip() or not value.isprintable():
        raise ValueError(f"{field} must have 1..64 printable characters and no surrounding whitespace")


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    validate(data)
    return data


def validate(s):
    fields(s, "title bpm division length voices".split(), "score", ("cues",))
    name_field(s["title"], "title")
    integer(s["bpm"], "bpm", 32, 300)
    integer(s["division"], "division", 1, 16)
    if PPQ % s["division"]:
        raise ValueError("division must divide 480 ticks exactly")
    integer(s["length"], "length", 1, 4096)
    voices = s["voices"]
    if not isinstance(voices, list) or not 1 <= len(voices) <= len(CHANNELS):
        raise ValueError("voices must contain 1..15 entries")
    names = set()
    for i, v in enumerate(voices, 1):
        fields(v, "name timbre hits steps rotation pitches velocities gate pan".split(), f"voice {i}")
        name_field(v["name"], f"voice {i} name")
        if v["name"] in names:
            raise ValueError(f"duplicate voice {v['name']}")
        names.add(v["name"])
        if not isinstance(v["timbre"], str) or v["timbre"] not in PROGRAM:
            raise ValueError(f"{v['name']}: timbre must be one of {', '.join(PROGRAM)}")
        n = integer(v["steps"], "steps", 1, 128)
        integer(v["hits"], "hits", 0, n)
        integer(v["rotation"], "rotation", -1_000_000, 1_000_000)
        integer(v["gate"], "gate", 1, 100)
        integer(v["pan"], "pan", 0, 127)
        for key, low in (("pitches", 0), ("velocities", 1)):
            values = v[key]
            if not isinstance(values, list) or not 1 <= len(values) <= 128:
                raise ValueError(f"{key} must be a list with 1..128 values")
            for value in values:
                integer(value, key, low, 127)

    if "cues" in s:
        cues = s["cues"]
        if not isinstance(cues, list) or not 1 <= len(cues) <= s["length"]:
            raise ValueError("cues must be a nonempty list within score length")
        previous = -1
        for cue in cues:
            fields(cue, ("step", "name", "play"), "cue")
            name_field(cue["name"], "cue name")
            step = integer(cue["step"], "cue step", 0, s["length"]-1)
            if step <= previous or (previous == -1 and step != 0):
                raise ValueError("cues must start at step 0 and increase strictly")
            play = cue["play"]
            if (not isinstance(play, list)
                    or not all(isinstance(v, str) and v in names for v in play)
                    or len(play) != len(set(play))):
                raise ValueError("cue play must list distinct known voices")
            previous = step


def cue_ends(s, voice_name):
    """For each step find the next mute; zero marks a silent step."""
    cues = s.get("cues")
    if cues is None:
        return [s["length"]] * s["length"]
    ends = [0] * s["length"]
    right = s["length"]
    mute = right
    for cue in reversed(cues):
        left = cue["step"]
        if voice_name in cue["play"]:
            ends[left:right] = [mute] * (right-left)
        else:
            mute = left
        right = left
    return ends


def positions(k, n):
    """Upper mechanical word, indexed at its first hit; E(3,8) = x..x..x."""
    return [(j*n+k-1)//k for j in range(k)]


@dataclass(frozen=True)
class Note:
    start: int
    end: int
    voice: int
    pitch: int
    velocity: int


def timing(s):
    return (round(Fraction(60_000_000, s["bpm"])), PPQ // s["division"])


def compile_score(s):
    """Pitch and velocity follow a hit through rotation, including wraparound."""
    _, unit = timing(s)
    notes = []
    for track, v in enumerate(s["voices"]):
        k, n = v["hits"], v["steps"]
        phases = positions(k, n)
        if not phases:
            continue
        rotation = v["rotation"] % n
        allowed_until = cue_ends(s, v["name"])
        for step in range(s["length"]):
            cycle, phase = divmod(step - rotation, n)
            i = bisect_right(phases, phase) - 1
            if not allowed_until[step] or phases[i] != phase:
                continue
            ordinal = cycle*k + i
            following = phases[i+1] if i+1 < k else n
            duration = max(1, (unit * (following - phase) * v["gate"] + 50)//100)
            end = min(allowed_until[step]*unit, step*unit + duration)
            notes.append(Note(step*unit, end, track, v["pitches"][ordinal % len(v["pitches"])],
                              v["velocities"][ordinal % len(v["velocities"])]))
    return sorted(notes, key=lambda e: (e.start, e.voice))


def grid(s, notes, start, count):
    if start < 0 or start >= s["length"] or count < 1:
        raise ValueError("display range must start in score and contain at least one step")
    stop = min(start + count, s["length"])
    unit = timing(s)[1]
    print(f"{s['title']}  |  {s['bpm']} BPM  |  {s['division']} steps/beat")
    period = lcm(*(v["steps"] for v in s["voices"]))
    print(f"Cycle boundaries realign every {period} steps. x = attack, . = no new attack")
    if "cues" in s:
        print("Cues: " + "  /  ".join(f"{c['step']} {c['name']}" for c in s["cues"]))
    starts = {(n.voice, n.start//unit) for n in notes}
    for page in range(start, stop, 32):
        width = min(stop-page, 32)
        print(f"\nSteps {page}–{page + width-1} (zero-based)")
        for track, v in enumerate(s["voices"]):
            marks = ["x" if (track, step) in starts else "." for step in range(page, page+width)]
            groups = []
            for offset, mark in enumerate(marks):
                if offset == 0 or (page + offset) % s["division"] == 0:
                    groups.append("")
                groups[-1] += mark
            print(f"{v['name']:14} {v['hits']:2}/{v['steps']:<2} r{v['rotation']:+3}  {' '.join(groups)}")
