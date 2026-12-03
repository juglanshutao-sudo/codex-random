#!/usr/bin/env python3
"""File-level drum-note translation with an order-sensitive release audit."""
import sys
sys.dont_write_bytecode = True

import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import tempfile

from audit import run
from smf import parse
from mapping_sheet import mapping_csv, kit_csv, prepare


def inventory(fmt, ppqn, tracks):
    print(f"SMF {fmt} · {ppqn} ticks/quarter · {len(tracks)} tracks")
    for num, track in enumerate(tracks, 1):
        title = next((e.data.decode("utf-8", "replace") for e in track if e.meta == 3), "")
        print(f"Track {num} {ascii(title)} · end tick {track[-1].tick}")
        keys = defaultdict(lambda: defaultdict(int))
        for ev in track:
            if ev.keyed:
                counts = keys[(ev.status & 15) + 1]
                counts[ev.data[0]] += int(ev.on)
        for ch, counts in sorted(keys.items()):
            summary = ", ".join(f"{key}×{count}" for key, count in sorted(counts.items()))
            print(f"  Channel {ch} · key × attacks (includes pressure-only keys): {summary}")


def publish(path, data):
    # Hard linking publishes a complete file and fails atomically on an existing name.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".drum-map-", delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def verify_paths(destinations):
    seen = set()
    for path in destinations:
        if path is None:
            continue
        if path.is_symlink() or path.exists():
            raise ValueError(f"destination already exists: {path}; choose a new path")
        resolved = path.resolve()
        if resolved in seen:
            raise ValueError("report and MIDI require different paths")
        if not path.parent.is_dir():
            raise ValueError(f"missing destination directory: {path.parent}")
        seen.add(resolved)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for cmd, desc in (("inspect", "list tracks, channels and source keys"),
                      ("prepare", "build an editable mapping sheet from the selected performance"),
                      ("audit", "preview the translation and identify release conflicts"),
                      ("convert", "audit and export to a new MIDI file")):
        p = subs.add_parser(cmd, help=desc)
        p.add_argument("midi", type=Path)
        if cmd != "inspect":
            p.add_argument("--track", required=True, type=int, help="1-based track number")
            p.add_argument("--channel", required=True, type=int, help="MIDI channel 1–16")
        if cmd == "prepare":
            p.add_argument("--source-kit", type=Path, help="optional source key,name CSV")
            p.add_argument("--target-kit", type=Path, help="optional destination key,name CSV")
            p.add_argument("--reuse", type=Path, help="previous decisions or partial mapping sheet")
            p.add_argument("--output", required=True, type=Path, help="new editable mapping CSV")
        if cmd in ("audit", "convert"):
            p.add_argument("--map", required=True, type=Path, help="UTF-8 CSV")
            p.add_argument("--report", type=Path, help="also save JSON to a new file")
        if cmd == "convert":
            p.add_argument("--output", required=True, type=Path, help="new MIDI path")
    args = parser.parse_args(argv)
    try:
        raw = args.midi.read_bytes()
        fmt, ppqn, tracks = parse(raw)
        if args.command == "inspect":
            inventory(fmt, ppqn, tracks)
            return 0
        if not 1 <= args.track <= len(tracks) or not 1 <= args.channel <= 16:
            raise ValueError(f"select track 1–{len(tracks)} and channel 1–16")
        if args.command == "prepare":
            verify_paths([args.output])
            reuse = mapping_csv(args.reuse, draft=True) if args.reuse else ({}, {})
            sheet, decisions = prepare(tracks[args.track - 1], args.channel, kit_csv(args.source_kit),
                                       kit_csv(args.target_kit), reuse, args.target_kit is not None)
            publish(args.output, sheet)
            print(json.dumps({"track": args.track, "channel": args.channel, "keys": decisions,
                              "unresolved": sum(d["target"] is None for d in decisions)},
                             indent=2, ensure_ascii=False))
            return 0
        mapping, names = mapping_csv(args.map)
        out = getattr(args, "output", None)
        verify_paths([out, args.report])
        report, patches = run(ppqn, tracks, args.track, args.channel, mapping)
        for row in report["keys"]:
            row.update(names.get(row["source"], {}))
        report["format"] = fmt
        encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.report:
            publish(args.report, encoded.encode("utf-8"))
        sys.stdout.write(encoded)
        if report["issues"]:
            return 2
        if out:
            translated = bytearray(raw)
            for offset, key in patches:
                translated[offset] = key
            publish(out, translated)
        return 0
    except (ValueError, OSError, csv.Error) as exc:
        print(f"drum-map: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
