"""Export one ranked route as a single-part MusicXML 4.0 tablature score."""
from fractions import Fraction
from itertools import groupby
from math import lcm
from xml.etree import ElementTree as ET

from score import NOTE_RE, parse_pitch

CHROMATIC = "C C# D D# E F F# G G# A A# B".split()


def child(parent, tag, text):
    element = ET.SubElement(parent, tag)
    element.text = str(text)
    return element


def write_pitch(element, midi, label, prefix=""):
    # Retain enharmonic spelling when the written and sounding pitches agree.
    spelling = label if parse_pitch(label) == midi else CHROMATIC[midi % 12] + str(midi // 12 - 1)
    name, accidental, octave = NOTE_RE.fullmatch(spelling).groups()
    if not 0 <= int(octave) <= 9:
        raise ValueError(f"{spelling}: MusicXML 4.0 represents written octaves 0..9")
    child(element, prefix+"step", name.upper())
    if accidental:
        child(element, prefix+"alter", -1 if accidental in ("b", "♭") else 1)
    child(element, prefix+"octave", int(octave))


def configure(attributes, tuning):
    # The input specifies bar boundaries explicitly and may contain irregular bars.
    ET.SubElement(ET.SubElement(attributes, "time"), "senza-misura")
    clef = ET.SubElement(attributes, "clef")
    child(clef, "sign", "TAB")
    child(clef, "line", min(5, len(tuning)))
    staff = ET.SubElement(attributes, "staff-details")
    child(staff, "staff-lines", len(tuning))
    for line, label in enumerate(tuning, 1):
        tuned = ET.SubElement(staff, "staff-tuning", line=str(line))
        write_pitch(tuned, parse_pitch(label), label, prefix="tuning-")


NOTE_TYPES = ("maxima", "long", "breve", "whole", "half", "quarter", "eighth",
              "16th", "32nd", "64th", "128th", "256th", "512th", "1024th")
TYPE_BEATS = [(name, Fraction(32, 2**i)) for i, name in enumerate(NOTE_TYPES)]
DOTTED = {base * (2 - Fraction(1, 2**dots)): (name, dots)
          for name, base in TYPE_BEATS for dots in range(4)}


def write_rhythm(note, beats):
    if beats in DOTTED:
        name, dots = DOTTED[beats]
        child(note, "type", name)
        for _ in range(dots):
            ET.SubElement(note, "dot")
    else:
        # A tuplet changes the written note's duration by normal/actual.
        name, base = next(((n, b) for n, b in reversed(TYPE_BEATS) if b >= beats), TYPE_BEATS[0])
        child(note, "type", name)
        ratio = beats / base
        mod = ET.SubElement(note, "time-modification")
        child(mod, "actual-notes", ratio.denominator)
        child(mod, "normal-notes", ratio.numerator)


def export_xml(data, pick):
    if pick > len(data["routes"]):
        raise ValueError(f"requested route {pick}; only {len(data['routes'])} distinct tab(s) available")
    route = data["routes"][pick-1]
    root = ET.Element("score-partwise", version="4.0")
    parts = ET.SubElement(root, "part-list")
    part_info = ET.SubElement(parts, "score-part", id="P1")
    child(part_info, "part-name", f"Fretwalk route {pick}")
    part = ET.SubElement(root, "part", id="P1")
    previous_divisions = None
    for bar, group in groupby(route["events"], key=lambda event: event["bar"]):
        measure = ET.SubElement(part, "measure", number=str(bar))
        timed = [(event, Fraction(event["beats"])) for event in group]
        divisions = 1
        for _, beats in timed:
            divisions = lcm(divisions, beats.denominator)
            if divisions > 16383:
                break
        for event, beats in timed:
            # For unusual denominators, set divisions locally instead of building
            # an unbounded per-measure LCM. Durations always stay exact.
            unit = divisions if divisions <= 16383 else beats.denominator
            if unit != previous_divisions:
                attributes = ET.SubElement(measure, "attributes")
                child(attributes, "divisions", unit)
                if previous_divisions is None:
                    configure(attributes, data["tuning"])
                previous_divisions = unit
            note = ET.SubElement(measure, "note")
            if event["midi"] is None:
                ET.SubElement(note, "rest")
            else:
                pitch = ET.SubElement(note, "pitch")
                write_pitch(pitch, event["midi"], event["note"])
            child(note, "duration", int(beats * unit))
            child(note, "voice", 1)
            write_rhythm(note, beats)
            if event["midi"] is not None:
                technical = ET.SubElement(ET.SubElement(note, "notations"), "technical")
                child(technical, "string", event["string"])
                child(technical, "fret", event["fret"])
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
