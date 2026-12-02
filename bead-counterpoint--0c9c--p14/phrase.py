"""Validation and replay of a score plus its row-cycle edits."""
import hashlib
import json
import re
from cycles import switch

FORMAT = "bead-counterpoint/1"


def fields(value, names, label):
    if type(value) is not dict or set(value) != set(names.split()):
        raise ValueError(f"{label} requires exactly these keys: {names}")


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")


def label(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 80 or not value.isprintable():
        raise ValueError(f"{name} must be 1..80 printable characters")


def validate(score):
    fields(score, "format title bpm palette voices matrix moves", "score")
    if score["format"] != FORMAT:
        raise ValueError("unsupported score format")
    label(score["title"], "title")
    integer(score["bpm"], 35, 260, "bpm")
    palette = score["palette"]
    if type(palette) is not dict or not 2 <= len(palette) <= 15:
        raise ValueError("use 2..15 palette symbols")
    n = len(palette)
    for key, note in palette.items():
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,11}", key):
            raise ValueError("symbol names must be short ASCII identifiers")
        integer(note, 0, 127, "MIDI note")
    if len(set(palette.values())) != n:
        raise ValueError("give each symbol a distinct MIDI pitch")
    voices = score["voices"]
    if type(voices) is not list or len(voices) != n:
        raise ValueError("give each matrix row one voice")
    for voice in voices:
        fields(voice, "name program octave velocity", "voice")
        label(voice["name"], "voice name")
        integer(voice["program"], 0, 127, "GM program")
        integer(voice["octave"], -10, 10, "octave")
        integer(voice["velocity"], 1, 127, "velocity")
        for pitch in palette.values():
            integer(pitch + 12 * voice["octave"], 0, 127, "sounding note")
    grid = score["matrix"]
    if type(grid) is not list or len(grid) != n:
        raise ValueError("matrix must have one row per symbol")
    for row in grid:
        if type(row) is not list or len(row) != n or not all(isinstance(x, str) for x in row) or set(row) != set(palette):
            raise ValueError("each row must play every palette symbol once")
    if any(set(col) != set(palette) for col in zip(*grid)):
        raise ValueError("each beat must contain every palette symbol once")
    if type(score["moves"]) is not list:
        raise ValueError("moves must be an ordered list")


def stamp(score, grid):
    material = {k: v for k, v in score.items() if k not in ("moves", "matrix")}
    material["matrix"] = grid
    raw = json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def event(score, grid, a, b, anchor):
    changed, beats = switch(grid, a, b, anchor)
    return changed, dict(voices=[a, b], anchor=anchor, beats=beats,
                         before=stamp(score, grid), after=stamp(score, changed))


def replay(score, at=None):
    validate(score)
    moves = score["moves"]
    if at is None:
        at = len(moves)
    integer(at, 0, len(moves), "revision")
    grid = score["matrix"]
    selected = grid
    for revision, move in enumerate(moves, 1):
        fields(move, "voices anchor beats before after", f"move {revision}")
        if type(move["voices"]) is not list or len(move["voices"]) != 2 or type(move["anchor"]) is not str:
            raise ValueError(f"invalid voice/anchor at move {revision}")
        grid, expected = event(score, grid, *move["voices"], move["anchor"])
        if json.dumps(expected, sort_keys=True) != json.dumps(move, sort_keys=True):
            raise ValueError(f"move {revision} disagrees with the reconstructed switch")
        if revision == at:
            selected = grid
    return selected


def note_name(pitch):
    return f"{('C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B')[pitch % 12]}{pitch // 12 - 1}"


def pitch(score, voice, symbol):
    return score["palette"][symbol] + 12 * score["voices"][voice - 1]["octave"]
