"""Convert a synchronized MIDI performance into a frame-addressed edit cue sheet."""
import argparse
import csv
from fractions import Fraction
import json
from itertools import groupby
import math
from pathlib import Path
import sys

from smf import load
from timebase import ClockError, RATES

ENCODINGS = ("utf-8", "latin-1", "cp1252", "shift_jis", "gb18030")
COLUMNS = ("timecode", "reel_frame", "elapsed_frame", "seconds", "subframe", "tick",
           "track", "track_name", "event", "kind", "text", "text_hex", "byte")


def reel(args):
    rate = RATES[args.rate]
    start = rate.address(0) if args.start is None else args.start
    return rate, start, rate.frame(start)


def sheet(path, rate_key, start, encoding):
    rate = RATES[rate_key]
    origin = rate.frame(start)
    info, tracks, timeline = load(path, encoding)
    rows = []
    for track in tracks:
        for cue in track.cues:
            seconds = timeline.at(cue["tick"])
            position = seconds * rate.fps
            frame = math.floor(position)
            rows.append(dict(cue, track_name=track.name, seconds=str(seconds), subframe=str(position-frame),
                             elapsed_frame=frame, reel_frame=origin+frame, timecode=rate.address(origin+frame)))
    rows.sort(key=lambda row: (row["tick"], row["track"], row["event"]))
    return dict(schema="conductor-clock/1", source=info, division=timeline.basis, rate=rate_key,
                fps=str(rate.fps), start=start, rounding="floor", tempo_events=timeline.tempo_events, rows=rows)


def json_text(data):
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def ffmetadata(data):
    """Place cues on media starting at reel origin; simultaneous cues share a chapter."""
    rate = RATES[data["rate"]]
    unit = f"{rate.fps.denominator}/{rate.fps.numerator}"
    lines = [";FFMETADATA1"]
    for frame, cues in groupby(data["rows"], key=lambda row: row["elapsed_frame"]):
        title = " | ".join(f"{cue['text']} [T{cue['track']}]" for cue in cues)
        if "\0" in title or "\r" in title:
            raise ClockError("FFmetadata chapter titles cannot carry NUL or CR; use JSON for exact text")
        value = "".join(("\\" + ch) if ch in "\\=;#\n" else ch for ch in title)
        lines.extend(("[CHAPTER]", "TIMEBASE=" + unit, "START=" + str(frame),
                      "END=" + str(frame + 1), "title=" + value))
    return "\n".join(lines) + "\n"


def emit(data, args):
    if args.format == "json":
        value = json_text(data)
    elif args.format == "ffmetadata":
        value = ffmetadata(data)
    else:
        import io
        buf = io.StringIO(newline="")
        writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(data["rows"])
        value = buf.getvalue()
    if args.out is None:
        sys.stdout.write(value)
    else:
        # Exclusive creation also protects the source from aliases and symlinks.
        with args.out.open("x", encoding="utf-8", newline="") as out:
            out.write(value)


def locate(args):
    rate, _, origin = reel(args)
    frame = rate.frame(args.address) - origin
    if frame < 0:
        raise ClockError("address is before reel origin")
    info, tracks, timeline = load(args.midi, args.encoding)
    stop = frame + 1 if args.until is None else rate.frame(args.until) - origin
    if stop <= frame:
        raise ClockError("OUT address must follow IN within the same reel")
    begin = timeline.inverse(Fraction(frame, 1) / rate.fps)
    end = timeline.inverse(Fraction(stop, 1) / rate.fps)
    first = math.ceil(begin)
    last = min(math.ceil(end) - 1, info["end_tick"])
    cues = [dict(cue) for track in tracks for cue in track.cues if first <= cue["tick"] <= last]
    cues.sort(key=lambda row: (row["tick"], row["track"], row["event"]))
    ticks = [first, last] if first <= last else []
    if args.until is None:
        extra = dict(file_ticks_in_frame=ticks)
    else:
        extra = dict(until_exclusive=args.until, frame_count=stop-frame, file_ticks_in_range=ticks)
    return dict(address=args.address, elapsed_frame=frame, start_tick_exact=str(begin),
                end_tick_exclusive_exact=str(end), song_end_tick=info["end_tick"],
                cues=cues, **extra)


def unique_fields(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ClockError(f"duplicate JSON field {key!r}")
        record[key] = value
    return record


def reject_constant(token):
    raise ClockError(f"invalid JSON numeric constant {token!r}")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    exp = cmds.add_parser("export", help="write the cue sheet to stdout or a new file")
    loc = cmds.add_parser("locate", help="find every file tick and cue belonging to a timecode")
    for sub in [exp, loc]:
        sub.add_argument("midi", type=Path)
        sub.add_argument("--rate", choices=RATES, default="29.97df")
        sub.add_argument("--start", help="timecode for tick 0, default zero")
        sub.add_argument("--encoding", choices=ENCODINGS, default="utf-8")
    exp.add_argument("--out", type=Path, help="create a new UTF-8 file")
    exp.add_argument("--format", choices=["json", "csv", "ffmetadata"], default="csv")
    loc.add_argument("address")
    loc.add_argument("--until", help="optional exclusive OUT timecode for an edit range")
    audit = cmds.add_parser("audit", help="reopen a JSON sheet and check it against its MIDI")
    audit.add_argument("midi", type=Path)
    audit.add_argument("json_sheet", type=Path)
    args = parser.parse_args()
    if args.command == "export":
        _, start, _ = reel(args)
        emit(sheet(args.midi, args.rate, start, args.encoding), args)
    elif args.command == "locate":
        print(json_text(locate(args)), end="")
    else:
        supplied = json.loads(args.json_sheet.read_text(encoding="utf-8"),
                              object_pairs_hook=unique_fields, parse_constant=reject_constant)
        if not isinstance(supplied, dict) or supplied.get("schema") != "conductor-clock/1":
            raise ClockError("unknown JSON cue sheet schema")
        source = supplied.get("source")
        if not isinstance(source, dict) or source.get("encoding") not in ENCODINGS:
            raise ClockError("invalid source or encoding")
        if supplied.get("rate") not in tuple(RATES) or not isinstance(supplied.get("start"), str):
            raise ClockError("invalid rate or origin")
        expected = sheet(args.midi, supplied["rate"], supplied["start"], source["encoding"])
        # Serialize to distinguish JSON booleans/floats from integer fields.
        if json.dumps(supplied, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ClockError("sheet differs from recomputed MIDI cue sheet")
        print(f"OK: {len(expected['rows'])} cues, MIDI SHA-256 {source['sha256']}")


if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError) as error:
        sys.exit(f"conductor: {error}")
