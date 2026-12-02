#!/usr/bin/env python3
"""Compile an offline, single-universe lighting rehearsal and read back frames."""
import argparse
import bisect
import csv
import json
import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory


def unique_keys(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError(f"duplicate key: {key}")
        out[key] = value
    return out


def fields(obj, context, *required):
    if not isinstance(obj, dict) or set(obj) != set(required):
        raise ValueError(f"{context} requires exactly: {', '.join(required)}")


def number(value, context, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{context} must be an integer in {low}..{high}")
    return value


def label(value, context):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{context} must be nonempty single-line text")
    return value


CHANNEL_NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*"


def named(obj, context):
    if not isinstance(obj, dict) or not obj:
        raise ValueError(f"{context} must be a nonempty object")
    for key in obj:
        if not re.fullmatch(CHANNEL_NAME, key):
            raise ValueError(f"invalid {context} name: {key}")
    return obj


@dataclass(frozen=True)
class Ramp:
    start: int
    end: int
    origin: Fraction
    target: int
    owner: str
    delay: int = 0

    def value(self, t):
        if t >= self.end:
            return Fraction(self.target)
        motion_at = self.start + self.delay
        if t <= motion_at:
            return self.origin
        return self.origin + (self.target - self.origin) * Fraction(t - motion_at, self.end - motion_at)


def dmx(value):
    return int(value + Fraction(1, 2))


def compile_score(data, dest):
    fields(data, "show", "title", "duration_ms", "step_ms", "patch", "scenes", "cues")
    title = label(data["title"], "title")
    end = number(data["duration_ms"], "duration_ms", 0, 86_400_000)
    step = number(data["step_ms"], "step_ms", 1, 86_400_000)
    patch = named(data["patch"], "patch")
    tracks, used = {}, set()
    for ch, spec in patch.items():
        fields(spec, ch, "address", "initial")
        address = number(spec["address"], ch + ".address", 1, 512)
        if address in used:
            raise ValueError(f"address {address} is patched twice")
        used.add(address)
        initial = number(spec["initial"], ch + ".initial", 0, 255)
        tracks[ch] = [Ramp(0, 0, Fraction(initial), initial, "@patch")]
    channels = sorted(patch, key=lambda ch: patch[ch]["address"])
    scenes = named(data["scenes"], "scenes")
    for scene, levels in scenes.items():
        named(levels, scene)
        for ch, value in levels.items():
            if ch not in patch:
                raise ValueError(f"scene {scene} uses unpatched channel {ch}")
            number(value, scene + "." + ch, 0, 255)
    if not isinstance(data["cues"], list):
        raise ValueError("cues must be an array")
    seen, previous = set(), -1
    sheet = [f"{title} | LIGHTING CALLS", "Universe 1 | times in milliseconds", ""]
    events = []
    discrete = any(isinstance(cue, dict) and "timing" in cue for cue in data["cues"])
    for cue in data["cues"]:
        keys = ["id", "at_ms", "fade_ms", "scene", "call"]
        if isinstance(cue, dict) and "timing" in cue:
            keys.append("timing")
        fields(cue, "cue", *keys)
        cid = label(cue["id"], "cue.id")
        if cid == "@patch" or cid in seen:
            raise ValueError(f"duplicate or reserved cue ID: {cid}")
        seen.add(cid)
        at = number(cue["at_ms"], cid + ".at_ms", 0, end)
        fade = number(cue["fade_ms"], cid + ".fade_ms", 0, end - at)
        if at <= previous:
            raise ValueError("cue times must increase strictly")
        previous = at
        scene = label(cue["scene"], cid + ".scene")
        if scene not in scenes:
            raise ValueError(f"{cid} uses unknown scene {scene}")
        timing = {}
        if "timing" in cue:
            for ch, times in named(cue["timing"], cid + ".timing").items():
                if ch not in scenes[scene]:
                    raise ValueError(f"{cid}: discrete timing requires a move for {ch}")
                fields(times, cid + "." + ch, "delay_ms", "fade_ms")
                delay = number(times["delay_ms"], cid + "." + ch + ".delay_ms", 0, end - at)
                span = number(times["fade_ms"], cid + "." + ch + ".fade_ms", 0, end - at - delay)
                timing[ch] = delay, span
        call = label(cue["call"], cid + ".call")
        sheet.append(f"{at:>8} ms   {cid} GO   {call}   [{scene}, {fade} ms]")
        for ch in channels:
            old = tracks[ch][-1]
            value = old.value(at)
            action = "track"
            new = old
            if ch in scenes[scene]:
                delay, span = timing.get(ch, (0, fade))
                action = "snap" if span == 0 else "fade"
                new = Ramp(at, at + delay + span, value, scenes[scene][ch], cid, delay)
                tracks[ch].append(new)
            events.append([cid, at, scene, ch, patch[ch]["address"], action, old.owner,
                           str(value), new.owner, new.target, new.end])
            timing_text = ""
            if discrete:
                motion_at = new.start + new.delay
                events[-1].append(motion_at)
                timing_text = f"   motion {motion_at} ms"
            sheet.append(f"    {ch:<20} {action:<5} {value} -> {new.target}   source {new.owner}{timing_text}   ends {new.end} ms")
        sheet.append("")
    frame_count = end // step + 1 + bool(end % step)
    if frame_count * len(channels) > 10_000_000:
        raise ValueError("export exceeds 10 million DMX samples; increase step_ms")
    dest = Path(dest)
    if dest.exists():
        raise ValueError(f"output already exists: {dest}; choose a new directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        folder = Path(temp) / "output"
        folder.mkdir()
        with (folder / "trace.csv").open("w", encoding="utf-8", newline="") as fd:
            writer = csv.writer(fd)
            header = ["cue", "at_ms", "scene", "channel", "address", "action", "previous_source",
                      "before_exact", "source", "target_dmx", "nominal_end_ms"]
            if discrete:
                header.append("motion_at_ms")
            writer.writerow(header)
            writer.writerows(events)
        (folder / "calls.txt").write_text("\n".join(sheet) + "\n", encoding="utf-8")
        with (folder / "frames.csv").open("w", encoding="utf-8", newline="") as fd:
            writer = csv.writer(fd)
            writer.writerow(["time_ms", *[f"U1.{patch[ch]['address']:03d} {ch}" for ch in channels]])
            starts = {ch: [r.start for r in tracks[ch]] for ch in channels}
            for i in range(frame_count):
                t = min(i * step, end)
                row = []
                for ch in channels:
                    ramp = tracks[ch][bisect.bisect_right(starts[ch], t) - 1]
                    row.append(dmx(ramp.value(t)))
                writer.writerow([t, *row])
        folder.rename(dest)
    return f"{len(seen)} cues, {len(channels)} channels, {frame_count} frames"


def replay(framefile, t):
    """Inspect the most recent recorded frame, as a step-and-hold player would."""
    with Path(framefile).open(encoding="utf-8", newline="") as fd:
        reader = csv.reader(fd)
        header = next(reader, [])
        if len(header) < 2 or header[0] != "time_ms":
            raise ValueError("expected a Cuefade frames.csv header")
        names = set()
        last_address = 0
        for column in header[1:]:
            match = re.fullmatch(rf"U1\.([0-9]{{3}}) ({CHANNEL_NAME})", column)
            if not match:
                raise ValueError(f"invalid frame column: {column!r}")
            address, name = int(match[1]), match[2]
            if not last_address < address <= 512 or name in names:
                raise ValueError("frame columns require unique names and ascending addresses 1..512")
            last_address = address
            names.add(name)
        last = None
        previous = -1
        for row in reader:
            if len(row) != len(header):
                raise ValueError("wrong number of fields in frame")
            stamp = int(row[0])
            if stamp <= previous or (previous == -1 and stamp != 0):
                raise ValueError("frame times must increase from zero")
            previous = stamp
            levels = [number(int(x), "frame value", 0, 255) for x in row[1:]]
            if stamp <= t:
                last = dict(zip(header, [stamp, *levels]))
        if last is None or t > previous:
            raise ValueError("time outside recorded interval")
        return last


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compile_cmd = sub.add_parser("compile", help="write a new rehearsal directory")
    compile_cmd.add_argument("show", type=Path)
    compile_cmd.add_argument("out", type=Path)
    replay_cmd = sub.add_parser("replay", help="read the last emitted frame at or before a time")
    replay_cmd.add_argument("frames", type=Path)
    replay_cmd.add_argument("at_ms", type=int)
    args = parser.parse_args()
    try:
        if args.command == "compile":
            data = json.loads(args.show.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            print(compile_score(data, args.out))
        else:
            print(json.dumps(replay(args.frames, args.at_ms), ensure_ascii=False, indent=2))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"cuefade: {exc}\n")


if __name__ == "__main__":
    main()
