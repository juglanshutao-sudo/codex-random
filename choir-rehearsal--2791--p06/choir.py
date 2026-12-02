"""Build independent choral rehearsal tracks from partwise MusicXML."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
from dataclasses import dataclass, field
from fractions import Fraction
import io
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import smf


def number(value, label):
    try:
        return Fraction(value)
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"Invalid {label}: {value!r}") from exc


def positive(value, label):
    result = number(value, label)
    if result <= 0:
        raise ValueError(f"{label} must be positive")
    return result


@dataclass(frozen=True)
class WrittenNote:
    lane: tuple
    start: Fraction
    length: Fraction
    pitch: int
    ties: frozenset


@dataclass
class Bar:
    label: str
    implicit: bool
    length: Fraction = Fraction(0)
    meter: Fraction = Fraction(0)
    notes: list = field(default_factory=list)
    lanes: set = field(default_factory=set)
    tempos: list = field(default_factory=list)
    markers: list = field(default_factory=list)


@dataclass
class Sound:
    pitch: int
    start: Fraction
    end: Fraction


def read_pitch(item):
    if item.find("unpitched") is not None:
        raise ValueError("unpitched note needs a separate percussion map")
    names = {"C":0, "D":2, "E":4, "F":5, "G":7, "A":9, "B":11}
    step = item.findtext("pitch/step")
    if step not in names:
        raise ValueError(f"Invalid pitch step {step!r}")
    semitones = number(item.findtext("pitch/alter", "0"), "pitch alter")
    if semitones.denominator != 1:
        raise ValueError("Microtonal alter needs pitch-bend rendering")
    pitch = 12 * (int(item.findtext("pitch/octave", "")) + 1) + names[step] + int(semitones)
    if not 0 <= pitch <= 127:
        raise ValueError(f"MIDI pitch out of range: {pitch}")
    return pitch


def read_meter(time):
    if time.find("senza-misura") is not None:
        return Fraction(0)
    beats = time.findall("beats")
    units = time.findall("beat-type")
    if not beats or len(beats) != len(units):
        raise ValueError("Invalid time signature")
    return sum(sum(positive(n, "beats") for n in beat.text.split("+")) * 4 /
               positive(unit.text, "beat-type") for beat, unit in zip(beats, units))


def read_direction(item, cursor, divisions, bar):
    offset = number(item.findtext("offset", "0"), "direction offset") / divisions
    visual_position = cursor + offset
    for marker in item.findall("direction-type/rehearsal"):
        name = "".join(marker.itertext()).strip()
        if name:
            bar.markers.append((visual_position, name))
    sound = item if item.tag == "sound" else item.find("sound")
    if sound is None or sound.get("tempo") is None:
        metronome = item.find("direction-type/metronome")
        if metronome is not None:
            units = {"whole":4, "half":2, "quarter":1, "eighth":Fraction(1,2),
                     "16th":Fraction(1,4), "32nd":Fraction(1,8), "64th":Fraction(1,16)}
            unit = metronome.findtext("beat-unit", "")
            if unit not in units or metronome.find("per-minute") is None:
                raise ValueError("Supply a numeric sound tempo for this metronome relation")
            dots = len(metronome.findall("beat-unit-dot"))
            factor = 2 - Fraction(1, 2**dots)
            bpm = positive(metronome.findtext("per-minute"), "metronome rate")
            bar.tempos.append((visual_position, bpm * units[unit] * factor))
        return
    # An offset on sound overrides the direction offset. A direction offset
    # changes playback only when the XML explicitly requests sound="yes".
    position = cursor
    sound_offset = sound.find("offset")
    direction_offset = item.find("offset")
    if sound_offset is not None:
        position += number(sound_offset.text, "sound offset") / divisions
    elif direction_offset is not None and direction_offset.get("sound") == "yes":
        position += offset
    bar.tempos.append((position, positive(sound.get("tempo"), "sound tempo")))


def parse_part(part):
    bars = []
    divisions = Fraction(1)
    meter = Fraction(0)
    for measure in part.findall("measure"):
        label = measure.get("number", str(len(bars) + 1))
        bar = Bar(label, measure.get("implicit") == "yes", meter=meter)
        cursor = Fraction(0)
        previous = None
        try:
            for item in measure:
                if item.tag == "attributes":
                    if item.find("divisions") is not None:
                        divisions = positive(item.findtext("divisions"), "divisions")
                    if item.find("time") is not None:
                        if cursor:
                            raise ValueError("mid-measure meter change")
                        meter = bar.meter = read_meter(item.find("time"))
                elif item.tag in ("forward", "backup"):
                    span = positive(item.findtext("duration"), item.tag) / divisions
                    cursor += span if item.tag == "forward" else -span
                    if cursor < 0:
                        raise ValueError("backup crosses the beginning of the measure")
                elif item.tag in ("direction", "sound"):
                    read_direction(item, cursor, divisions, bar)
                elif item.tag == "note":
                    if item.find("grace") is not None:
                        previous = None
                        continue
                    lane = (part.get("id"), item.findtext("staff", "1"), item.findtext("voice", "1"))
                    bar.lanes.add(lane)
                    span = positive(item.findtext("duration"), "note duration") / divisions
                    start = cursor
                    if item.find("chord") is None:
                        cursor += span
                    elif previous is None or previous[0] != lane[2]:
                        raise ValueError("chord lacks a preceding pitched note in its voice")
                    else:
                        start = previous[1]
                    if item.find("rest") is None:
                        ties = frozenset(t.get("type") for t in item.findall("tie"))
                        bar.notes.append(WrittenNote(lane, start, span, read_pitch(item), ties))
                        previous = (lane[2], start)
                    else:
                        previous = None
                    bar.length = max(bar.length, start + span)
                if item.tag != "note":
                    previous = None
                bar.length = max(bar.length, cursor)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError(f"{part.get('id')} measure {label}: {exc}") from exc
        bars.append(bar)
    if not bars:
        raise ValueError(f"Part {part.get('id')} has no measures")
    return bars


def check_navigation(root):
    for element in root.iter():
        if element.tag in ("repeat", "ending", "measure-repeat", "multiple-rest", "octave-shift"):
            raise ValueError(f"Expand or resolve {element.tag} before exporting")
        if element.tag == "transpose":
            raise ValueError("Export a concert-pitch score without transpose")
        if element.tag == "sound" and set(element.attrib) & {"dacapo","dalsegno","tocoda","fine","forward-repeat"}:
            raise ValueError("Expand playback navigation before exporting")


def decode_notes(written):
    notes, active = [], {}
    previous = {}
    for note in sorted(written, key=lambda n: (n.start, n.pitch)):
        if note.ties - {"start","stop"}:
            raise ValueError(f"Invalid playback tie type {note.ties}")
        if "stop" in note.ties:
            sound = active.pop(note.pitch, None)
            if sound is None or sound.end != note.start:
                raise ValueError(f"Unmatched tie stop at quarter {note.start}, pitch {note.pitch}")
            sound.end += note.length
        else:
            if note.pitch in active:
                raise ValueError(f"Missing tie stop for pitch {note.pitch}")
            if note.pitch in previous and previous[note.pitch].end > note.start:
                raise ValueError(f"Overlapping unison at quarter {note.start}, pitch {note.pitch}")
            sound = Sound(note.pitch, note.start, note.start + note.length)
            notes.append(sound)
        previous[note.pitch] = sound
        if "start" in note.ties:
            active[note.pitch] = sound
    if active:
        raise ValueError("Unclosed playback tie at end of score")
    return notes


@dataclass
class Score:
    title: str
    names: dict
    voices: dict
    bars: list
    markers: dict
    tempos: dict
    end: Fraction
    ppq: int


def read_score(path):
    root = ET.parse(path).getroot()
    for el in root.iter():
        el.tag = el.tag.rsplit("}", 1)[-1]
    if root.tag != "score-partwise":
        raise ValueError("Export an uncompressed score-partwise MusicXML file")
    check_navigation(root)
    parts = root.findall("part")
    if not parts or any(not p.get("id") for p in parts):
        raise ValueError("Missing part or part ID")
    if len({p.get("id") for p in parts}) != len(parts):
        raise ValueError("Duplicate part ID")
    names = {p.get("id"): p.findtext("part-name") or p.get("id") for p in root.findall("part-list/score-part")}
    inputs = [parse_part(p) for p in parts]
    if any(len(bars) != len(inputs[0]) for bars in inputs):
        raise ValueError("Parts have different measure counts; expand condensed measures")
    beat = Fraction(0)
    written, markers, tempos, starts = defaultdict(list), defaultdict(list), {}, []
    for parallel in zip(*inputs):
        bar = parallel[0]
        if any(b.label != bar.label for b in parallel):
            raise ValueError(f"Measure labels disagree at {bar.label}")
        length = max(b.length for b in parallel)
        if not any(b.implicit for b in parallel):
            length = max(length, *(b.meter for b in parallel))
        if length <= 0:
            raise ValueError(f"Unknown duration of measure {bar.label}")
        starts.append((bar.label, beat))
        for b in parallel:
            for lane in b.lanes:
                written.setdefault(lane, [])
            for n in b.notes:
                written[n.lane].append(WrittenNote(n.lane, beat+n.start, n.length, n.pitch, n.ties))
            for offset, name in b.markers:
                if not 0 <= offset <= length:
                    raise ValueError(f"Marker outside measure {b.label}")
                if name not in markers[beat+offset]:
                    markers[beat+offset].append(name)
            for offset, bpm in b.tempos:
                if not 0 <= offset <= length or tempos.setdefault(beat+offset, bpm) != bpm:
                    raise ValueError(f"Conflicting or misplaced tempo in measure {b.label}")
        beat += length
    tempos.setdefault(Fraction(0), Fraction(120))
    if not written:
        raise ValueError("Score contains no pitched or rest lanes")
    voices = {lane: decode_notes(events) for lane, events in sorted(written.items())}
    positions = [n.start for v in voices.values() for n in v] + [n.end for v in voices.values() for n in v]
    ppq = smf.resolution([beat, *markers, *tempos, *positions])
    title = root.findtext("movement-title") or root.findtext("work/work-title") or Path(path).stem
    return Score(title, names, voices, starts, markers, tempos, beat, ppq)


def excerpt(score, spec):
    try:
        first, last = (int(x) for x in spec.split("-"))
    except ValueError as exc:
        raise ValueError("Expected --bars FIRST-LAST (one-based positions)") from exc
    if not 1 <= first <= last <= len(score.bars):
        raise ValueError(f"Bar positions must run in order from 1 through {len(score.bars)}")
    left = score.bars[first-1][1]
    right = score.bars[last][1] if last < len(score.bars) else score.end
    initial = max(q for q in score.tempos if q <= left)
    tempos = {Fraction(0): score.tempos[initial]}
    tempos.update((q-left, bpm) for q, bpm in score.tempos.items() if left < q < right)
    markers = {q-left: names for q, names in score.markers.items()
               if left <= q < right or q == right == score.end}
    voices = {}
    for lane, notes in score.voices.items():
        voices[lane] = [Sound(n.pitch, max(n.start, left)-left, min(n.end, right)-left)
                        for n in notes if n.start < right and n.end > left]
    bars = [(name, q-left) for name, q in score.bars[first-1:last]]
    events = [q for notes in voices.values() for n in notes for q in (n.start, n.end)]
    ppq = smf.resolution([right-left, *markers, *tempos, *events])
    return Score(score.title, score.names, voices, bars, markers, tempos, right-left, ppq)


def csv_file(header, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def timeline(score):
    changes = sorted(score.tempos)
    seconds = [Fraction(0)]
    for left, right in zip(changes, changes[1:]):
        seconds.append(seconds[-1] + (right-left) * smf.micros(score.tempos[left]) / 1000000)
    bars = dict((q, label) for label, q in score.bars)
    starts = sorted(bars)
    for q in sorted(bars.keys() | score.markers.keys()):
        index = bisect_right(changes, q) - 1
        t = seconds[index] + (q-changes[index]) * smf.micros(score.tempos[changes[index]]) / 1000000
        yield (bars[starts[bisect_right(starts, q)-1]], q, f"{float(t):.6f}", " / ".join(score.markers.get(q, [])))


def export(score, directory, selected):
    lanes = list(score.voices)
    if selected and any(i < 1 or i > len(lanes) for i in selected):
        raise ValueError(f"Invalid lane ID; choose 1 through {len(lanes)}")
    files = {}
    rows = []
    for i, (part, staff, voice) in enumerate(lanes, 1):
        if selected and i not in selected:
            continue
        filename = f"lane-{i:03d}.mid"
        name = score.names.get(part, part)
        label = f"{name} | staff {staff} | voice {voice}"
        notes = score.voices[part,staff,voice]
        files[filename] = smf.encode(notes, score.tempos, score.markers, score.end, score.ppq, label)
        rows.append((i, filename, name, part, staff, voice, len(notes)))
    files["lanes.csv"] = csv_file(("id","file","part_name","part","staff","voice","attacks"), rows)
    files["timeline.csv"] = csv_file(("measure","start_quarters","start_seconds","rehearsal"), timeline(score))
    directory.mkdir()
    created = []
    try:
        for name, data in files.items():
            path = directory / name
            with path.open("xb") as file:
                created.append(path)
                file.write(data)
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        directory.rmdir()
        raise
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    info = sub.add_parser("inspect", help="list score lanes and playable note counts")
    info.add_argument("score", type=Path)
    info.add_argument("--measures", action="store_true", help="list bar positions for --bars")
    cmd = sub.add_parser("export", help="create a new rehearsal directory")
    cmd.add_argument("score", type=Path)
    cmd.add_argument("directory", type=Path)
    cmd.add_argument("--lane", action="append", type=int, help="lane ID from inspect; may be repeated (default: all)")
    cmd.add_argument("--bars", metavar="FIRST-LAST", help="inclusive one-based positions from inspect --measures")
    args = parser.parse_args()
    try:
        score = read_score(args.score)
        if args.action == "inspect":
            print(f"{score.title} | {len(score.bars)} measures | {score.end} quarters")
            print("ID\tPART\tNAME\tSTAFF\tVOICE\tATTACKS")
            for i, (lane, notes) in enumerate(score.voices.items(), 1):
                part, staff, voice = lane
                print(i, part, score.names.get(part, part), staff, voice, len(notes), sep="\t")
            if args.measures:
                print("POSITION\tMEASURE\tSTART_QUARTERS")
                for i, (label, start) in enumerate(score.bars, 1):
                    print(i, label, start, sep="\t")
        else:
            if args.bars is not None:
                score = excerpt(score, args.bars)
            for row in export(score, args.directory, args.lane):
                print(f"{row[1]}  {row[2]}  staff={row[4]} voice={row[5]} attacks={row[6]}")
            print(f"{args.directory}/timeline.csv")
    except (OSError, ET.ParseError, ValueError) as exc:
        parser.exit(2, f"choir: {exc}\n")


if __name__ == "__main__":
    main()
