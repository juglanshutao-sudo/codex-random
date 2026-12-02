#!/usr/bin/env python3
"""Compile a FugueDeck text score into a portable MIDI project bundle."""
import argparse
import json
import os
import re
import struct
import sys
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path

PPQ = 480
MAX_TICK = 0x0fffffff
CHANNELS = [i for i in range(16) if i != 9]
NATURAL = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


class ScoreError(ValueError):
    pass


def fail(message):
    raise ScoreError(message)


def integer(value, low, high, name):
    if not re.fullmatch(r"[+-]?[0-9]{1,10}", value) or not low <= int(value) <= high:
        fail(f"{name} must be an integer from {low} to {high}")
    return int(value)


def ratio(value, allow_zero=False):
    if not re.fullmatch(r"[0-9]{1,9}(/[1-9][0-9]{0,8})?", value):
        fail(f"invalid beat value {value!r} (use N or N/D)")
    result = Fraction(value)
    if result == 0 and not allow_zero:
        fail("duration and stretch must be positive")
    return result


def tick(beat):
    result = beat * PPQ
    if result.denominator != 1:
        fail(f"beat {beat} is off the 1/{PPQ} quarter-note grid")
    if not 0 <= result <= MAX_TICK:
        fail(f"beat {beat} exceeds the MIDI time limit")
    return int(result)


def pitch(value):
    match = re.fullmatch(r"([A-G])([b#]?)(-1|[0-9])", value)
    if not match:
        fail(f"invalid pitch {value!r} (examples C4, Bb3, F#5)")
    letter, accidental, octave = match.groups()
    midi = 12 * (int(octave) + 1) + NATURAL[letter] + {"#": 1, "b": -1, "": 0}[accidental]
    if not 0 <= midi <= 127:
        fail(f"pitch {value} outside MIDI 0..127")
    return midi


def options(words, allowed):
    result = {}
    for word in words:
        name, sep, value = word.partition("=")
        if name not in allowed or name in result:
            fail(f"unknown or repeated option {name!r}")
        if name == "reverse":
            if sep:
                fail("use reverse without a value")
            value = True
        elif not value:
            fail(f"{name} requires a value")
        result[name] = value
    return result


def register(name, items):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name) or name in items:
        fail(f"invalid or duplicate name {name!r}")


def tunings(value, motif):
    pitches = {}
    for item in value.split(","):
        idx, sep, name = item.partition(":")
        if not sep or not re.fullmatch(r"[1-9][0-9]{0,8}", idx):
            fail("tune target must be a source token number and pitch (e.g. 3:F#4)")
        index = int(idx)
        if index > len(motif) or motif[index-1][0] is None or index in pitches:
            fail(f"tune target {index} is missing, a rest, or repeated")
        pitches[index] = pitch(name)
    return pitches


def realize(voice, motif, words, line):
    params = options(words[5:], {"reverse", "invert", "shift", "stretch", "velocity", "tune"})
    start = ratio(words[4], True)
    stretch = ratio(params.get("stretch", "1"))
    shift = integer(params.get("shift", "0"), -127, 127, "shift")
    axis = pitch(params["invert"]) if "invert" in params else None
    velocity = integer(params.get("velocity", str(voice["velocity"])), 1, 127, "velocity")
    edits = tunings(params["tune"], motif) if "tune" in params else {}
    tokens = list(enumerate(motif, 1))
    if "reverse" in params:
        tokens.reverse()
    now = start
    notes = []
    for index, (key, duration) in tokens:
        on, off = tick(now), tick(now + duration * stretch)
        if key is not None:
            note = (2 * axis - key if axis is not None else key) + shift
            note = edits.get(index, note)
            if not 0 <= note <= 127:
                fail(f"motif token {index} transformed to {note}, outside MIDI 0..127")
            notes.append(dict(on=on, off=off, pitch=note, velocity=velocity, token=index, line=line))
        now += duration * stretch
    voice["entries"].append(dict(line=line, motif=words[2], start=tick(start), end=tick(now), options=params))
    voice["notes"].extend(notes)


def compile_score(source):
    header, motifs, voices = {}, {}, {}
    placements = []
    for line, raw in enumerate(source.splitlines(), 1):
        words = raw.partition("//")[0].split()
        if not words:
            continue
        cmd = words[0]
        try:
            if cmd in ("title", "tempo", "meter"):
                if cmd in header or len(words) < 2:
                    fail(f"missing or repeated {cmd}")
                if cmd == "title":
                    header[cmd] = " ".join(words[1:])
                elif cmd == "tempo" and len(words) == 2:
                    header[cmd] = integer(words[1], 4, 1000, "tempo")
                elif cmd == "meter" and len(words) == 2 and re.fullmatch(r"[1-9][0-9]?/(1|2|4|8|16|32)", words[1]):
                    header[cmd] = words[1]
                else:
                    fail(f"invalid {cmd}")
            elif cmd == "motif" and len(words) >= 3:
                register(words[1], motifs)
                motif = []
                for word in words[2:]:
                    key, _, duration = word.partition(":")
                    motif.append((None if key == "R" else pitch(key), ratio(duration)))
                motifs[words[1]] = motif
            elif cmd == "voice" and len(words) >= 2:
                name = words[1]
                register(name, voices)
                if len(voices) >= len(CHANNELS):
                    fail("at most 15 pitched voices")
                params = options(words[2:], {"program", "velocity"})
                voices[name] = dict(name=name, channel=CHANNELS[len(voices)],
                                    program=integer(params.get("program", "0"), 0, 127, "program"),
                                    velocity=integer(params.get("velocity", "80"), 1, 127, "velocity"),
                                    entries=[], notes=[])
            elif cmd == "place" and len(words) >= 5 and words[3] == "at":
                placements.append((line, words))
            else:
                fail(f"invalid directive {cmd!r} or arguments")
        except ScoreError as error:
            raise ScoreError(f"line {line}: {error}") from error
    for name in ("title", "tempo", "meter"):
        if name not in header:
            fail(f"missing {name}")
    if not placements:
        fail("score needs a place directive")
    for line, words in placements:
        try:
            if words[1] not in voices or words[2] not in motifs:
                fail(f"unknown voice or motif in {words[1:3]}")
            realize(voices[words[1]], motifs[words[2]], words, line)
        except ScoreError as error:
            raise ScoreError(f"line {line}: {error}") from error
    for voice in voices.values():
        entries = voice["entries"]
        if not entries:
            fail(f"voice {voice['name']} has no entries")
        entries.sort(key=lambda e: e["start"])
        for prev, cur in zip(entries, entries[1:]):
            if prev["end"] > cur["start"]:
                fail(f"line {cur['line']}: overlap in {voice['name']} with line {prev['line']}")
        voice["notes"].sort(key=lambda n: n["on"])
    return dict(schema=1, **header, ppq=PPQ, end=max(v["entries"][-1]["end"] for v in voices.values()),
                voices=list(voices.values()))


def vlq(value):
    if not 0 <= value <= MAX_TICK:
        fail("MIDI value exceeds the four-byte VLQ limit")
    data = [value & 127]
    while value >= 128:
        value >>= 7
        data.append(128 | (value & 127))
    return bytes(reversed(data))


def meta(kind, payload):
    return bytes([255, kind]) + vlq(len(payload)) + payload


def track(events, end):
    previous = 0
    body = bytearray()
    for when, data in events + [(end, meta(47, b""))]:
        body.extend(vlq(when - previous))
        body.extend(data)
        previous = when
    return b"MTrk" + struct.pack(">I", len(body)) + body


def midi_bytes(score):
    num, den = map(int, score["meter"].split("/"))
    tempo = round(Fraction(60_000_000, score["tempo"]))
    timing = [(0, meta(3, score["title"].encode())), (0, meta(81, tempo.to_bytes(3, "big"))),
              (0, meta(88, bytes((num, den.bit_length()-1, 24, 8))))]
    tracks = [track(timing, score["end"])]
    for voice in score["voices"]:
        ch = voice["channel"]
        events = [(0, meta(3, voice["name"].encode())), (0, bytes((192 | ch, voice["program"])))]
        for n in voice["notes"]:
            events.append((n["on"], bytes((144 | ch, n["pitch"], n["velocity"]))))
            events.append((n["off"], bytes((128 | ch, n["pitch"], 0))))
        tracks.append(track(events, score["end"]))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ) + b"".join(tracks)


def save_bundle(source, path):
    source_bytes = source.encode("utf-8") if isinstance(source, str) else source
    score = compile_score(source_bytes.decode("utf-8-sig"))
    parts = {"score.fug": source_bytes, "score.mid": midi_bytes(score),
             "events.json": (json.dumps(score, ensure_ascii=False, indent=2) + "\n").encode()}
    # The ZIP is the publication unit: readers see the old or the new complete set.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".fugue-", delete=False) as f:
        temp = Path(f.name)
    try:
        with zipfile.ZipFile(temp, "w") as archive:
            for name, data in parts.items():
                entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 .fug source")
    parser.add_argument("output", type=Path, help="destination .zip, replaced after validation")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".zip" or args.output.resolve() == args.source.resolve():
            fail("use a separate .zip destination")
        score = save_bundle(args.source.read_bytes(), args.output)
        total = sum(len(v["notes"]) for v in score["voices"])
        print(f"{score['title']} | {len(score['voices'])} voices | {total} notes | {score['end']} ticks")
    except (ValueError, OSError) as error:
        parser.exit(2, f"fugue: {error}\n")


if __name__ == "__main__":
    main()
