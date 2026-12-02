#!/usr/bin/env python3
"""Compile WAV reels and chapter starts to a portable SMIL sequence."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import wave
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from timeline import Position, Track, anchor_positions, clips

LEDGER = ["clip", "chapter", "title", "media", "rate_hz", "begin_frame", "end_frame",
          "book_begin_seconds", "book_end_seconds"]
NAV = ["chapter", "title", "target", "requested_seconds", "actual_seconds"]
NS = 1_000_000_000


@dataclass
class Book:
    title: str
    sources: list
    tracks: list
    titles: list
    times: list
    positions: list


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(value, context):
    require(isinstance(value, str) and value.strip() and value.isprintable(),
            f"{context}: expected a nonempty, printable title")
    return value


def read_track(path):
    with wave.open(str(path), "rb") as wav:
        track = Track(wav.getnframes(), wav.getframerate())
        require(track.frames > 0 and 0 < track.rate < NS, f"{path.name}: unsupported length or rate")
        width = wav.getnchannels() * wav.getsampwidth()
        count = 0
        while data := wav.readframes(65536):
            count += len(data)
        require(count == track.frames * width, f"{path.name}: incomplete PCM frames")
        return track


def load_book(manifest):
    raw = json.loads(manifest.read_text(encoding="utf-8-sig"), parse_float=str)
    require(isinstance(raw, dict), "expected a JSON object")
    title = label(raw.get("title"), "book")
    paths = raw.get("tracks")
    require(isinstance(paths, list) and paths, "tracks must be a nonempty ordered array")
    sources, tracks = [], []
    for item in paths:
        require(isinstance(item, str) and item, "each track must be a WAV path")
        source = manifest.parent / item
        sources.append(source)
        tracks.append(read_track(source))
    require(("chapters" in raw) != ("labels" in raw),
            "provide exactly one chapter source: chapters or labels")
    regions = []
    if "labels" in raw:
        require(isinstance(raw["labels"], str) and raw["labels"], "labels must be a text file path")
        chapters, regions = read_labels(manifest.parent / raw["labels"])
    else:
        chapters = raw["chapters"]
    require(isinstance(chapters, list) and chapters, "chapters must be a nonempty array")
    times, titles = [], []
    for i, chapter in enumerate(chapters, 1):
        require(isinstance(chapter, dict), f"chapter {i}: expected an object")
        titles.append(label(chapter.get("title"), f"chapter {i}"))
        start = chapter.get("start")
        require(type(start) in (int, str), f"chapter {i}: invalid start time")
        try:
            times.append(Fraction(start))
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError(f"chapter {i}: invalid time {start!r}") from error
    positions = anchor_positions(tracks, times)
    if regions:
        total = sum(t.duration for t in tracks)
        for i, (end, line) in enumerate(regions):
            if end == times[i]:
                continue
            if i + 1 < len(times):
                require(end == times[i + 1], f"labels line {line}: region must end at next label")
            else:
                # Audacity's usual six decimal places can round an EOF either way.
                tolerance = min(Fraction(1, 2 * tracks[-1].rate), Fraction(1, 2_000_000))
                require(abs(end - total) <= tolerance, f"labels line {line}: region must end at book end")
    return Book(title, sources, tracks, titles, times, positions)


def read_labels(path):
    chapters, regions = [], []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        cells = line.split("\t", 2)
        require(len(cells) == 3 and all(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", t)
                                         for t in cells[:2]),
                f"labels line {number}: expected standard tab-separated start, end and title")
        start, end = map(Fraction, cells[:2])
        require(end >= start, f"labels line {number}: end precedes start")
        chapters.append({"start": cells[0], "title": label(cells[2], f"labels line {number}")})
        regions.append((end, number))
    return chapters, regions


def media_name(index):
    return f"media/reel-{index + 1:04}.wav"


def chapter_id(index):
    return f"ch-{index + 1:04}"


def clip_id(index):
    return f"clip-{index + 1:06}"


def clock(frame, rate):
    # Nearest nanosecond, ties upward, without floating-point arithmetic.
    ticks = (2 * frame * NS + rate) // (2 * rate)
    return f"npt={ticks // NS}.{ticks % NS:09d}s"


def unclock(value, rate):
    require(isinstance(value, str) and re.fullmatch(r"npt=[0-9]+\.[0-9]{9}s", value),
            f"invalid clip clock {value!r}")
    frame = int(Fraction(value[4:-1]) * rate + Fraction(1, 2))
    require(value == clock(frame, rate), f"clock {value} is off the {rate} Hz frame grid")
    return frame


def write_table(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def read_table(path, fields):
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.reader(source, delimiter="\t", strict=True)
        require(next(reader, None) == fields, f"{path.name}: unexpected header")
        return list(reader)


def export(book, target):
    (target / "media").mkdir()
    for i, path in enumerate(book.sources):
        shutil.copyfile(path, target / media_name(i))
    root = ET.Element("smil")
    header = ET.SubElement(root, "head")
    ET.SubElement(header, "meta", name="dc:title", content=book.title)
    sequence = ET.SubElement(ET.SubElement(root, "body"), "seq", id="reading-order")
    ledger, nav = [], []
    elapsed = Fraction(0)
    for serial, (chapter, track, start, stop) in enumerate(clips(book.tracks, book.positions)):
        cid = chapter_id(chapter)
        title = book.titles[chapter]
        if len(nav) == chapter:
            node = ET.SubElement(sequence, "seq", id=cid, title=title)
            nav.append((cid, title, f"book.smil#{cid}", book.times[chapter], elapsed))
        media = media_name(track)
        rate = book.tracks[track].rate
        aid = clip_id(serial)
        ET.SubElement(node, "audio", {"id": aid, "src": media,
                                     "clip-begin": clock(start, rate), "clip-end": clock(stop, rate)})
        end = elapsed + Fraction(stop - start, rate)
        ledger.append((aid, cid, title, media, rate, start, stop, elapsed, end))
        elapsed = end
    ET.indent(root)
    ET.ElementTree(root).write(target / "book.smil", encoding="utf-8", xml_declaration=True)
    write_table(target / "ledger.tsv", LEDGER, ledger)
    write_table(target / "navigation.tsv", NAV, nav)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def verify(book, target):
    """Walk emitted SMIL in playback order, reconstructing a continuous frame cursor."""
    document = ET.parse(target / "book.smil").getroot()
    require(document.tag == "smil" and [n.tag for n in document] == ["head", "body"],
            "invalid SMIL root")
    require(all("{http://www.w3.org/XML/1998/namespace}base" not in node.attrib
                for node in document.iter()), "xml:base changes the media resolution context")
    head, body = document
    require(len(head) == 1 and head[0].tag == "meta" and
            head[0].attrib == {"name": "dc:title", "content": book.title}, "book title differs")
    require(len(body) == 1 and body[0].tag == "seq" and body[0].attrib == {"id": "reading-order"},
            "missing reading sequence")
    groups = list(body[0])
    require(len(groups) == len(book.titles), "chapter count differs")
    for i, path in enumerate(book.sources):
        exported = target / media_name(i)
        require(digest(path) == digest(exported), f"{media_name(i)}: WAV content differs")
    ledger, nav = [], []
    index = frame = 0
    elapsed = Fraction(0)
    for chapter, group in enumerate(groups):
        cid = chapter_id(chapter)
        title = book.titles[chapter]
        require(group.tag == "seq" and group.attrib == {"id": cid, "title": title} and len(group),
                f"{cid}: invalid chapter sequence")
        require(Position(index, frame) == book.positions[chapter], f"{cid}: chapter starts on wrong frame")
        nav.append([cid, title, f"book.smil#{cid}", str(book.times[chapter]), str(elapsed)])
        for node in group:
            require(index < len(book.tracks), f"{cid}: audio extends beyond book end")
            track = book.tracks[index]
            aid = clip_id(len(ledger))
            media = media_name(index)
            require(node.tag == "audio" and not len(node) and node.get("id") == aid and
                    node.get("src") == media and set(node.attrib) == {"id", "src", "clip-begin", "clip-end"},
                    f"{aid}: wrong audio source, order or attributes")
            begin = unclock(node.get("clip-begin"), track.rate)
            end = unclock(node.get("clip-end"), track.rate)
            require(begin == frame and begin < end <= track.frames, f"{aid}: gap, overlap or invalid end")
            stop = elapsed + Fraction(end - begin, track.rate)
            ledger.append(list(map(str, (aid, cid, title, media, track.rate, begin, end, elapsed, stop))))
            frame, elapsed = end, stop
            if frame == track.frames:
                index, frame = index + 1, 0
    require(index == len(book.tracks), "book ends before the last WAV frame")
    require(read_table(target / "ledger.tsv", LEDGER) == ledger, "ledger rows differ from playback")
    require(read_table(target / "navigation.tsv", NAV) == nav, "navigation differs from chapter anchors")
    return (f"{len(groups)} chapters | {len(book.tracks)} WAV reels | {len(ledger)} clips | "
            f"{elapsed} seconds | {sum(t.frames for t in book.tracks)} source frames")


def compile_book(book, target):
    require(not target.exists() and not target.is_symlink(), f"output already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".chapterbook-") as stage:
        temp = Path(stage) / "book"
        temp.mkdir()
        export(book, temp)
        report = verify(book, temp)
        os.rename(temp, target)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("compile", "create a new portable output directory"),
                            ("verify", "reopen a compiled output against its source manifest")]:
        command = sub.add_parser(name, help=help_text)
        command.add_argument("manifest", type=Path)
        command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        book = load_book(args.manifest)
        report = (compile_book if args.command == "compile" else verify)(book, args.output)
        print("Verified", report)
    except (ValueError, OSError, EOFError, wave.Error, csv.Error, ET.ParseError) as error:
        print(f"chapterbook: {error or 'invalid or truncated file'}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
