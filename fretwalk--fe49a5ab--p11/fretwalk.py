"""Find ranked, pitch-preserving tablatures for a monophonic phrase."""
import argparse
import itertools
import json
from pathlib import Path
import sys

from musicxml import export_xml
from score import parse_pitch, read_score
from solver import Weights, measures, ranked


def report(events, tuning, frets, span, weights, k, transpose):
    pitches = [event.pitch for event in events if event.pitch is not None]
    pins = [event.string for event in events if event.pitch is not None]
    neck = [parse_pitch(note) for note in tuning]
    for i, event in enumerate(events, 1):
        if event.string is not None and (event.string > len(neck)
                or not 0 <= event.pitch - neck[-event.string] <= frets):
            raise ValueError(f"bar {event.bar}, event {i}: {event.label} cannot be played on requested string {event.string}")
        if event.pitch is not None and not any(0 <= event.pitch - p <= frets for p in neck):
            raise ValueError(f"bar {event.bar}, event {i}: {event.label} (sounding MIDI {event.pitch}) "
                             f"is unreachable on {' '.join(tuning)} with frets 0..{frets}")
    routes = []
    for cost, states in ranked(pitches, neck, frets, span, weights, k, pins):
        performance = []
        previous = None
        total = dict(shift=0, cross=0, reach=0)
        played = iter(states)
        for event in events:
            row = dict(bar=event.bar, note=event.label, beats=str(event.beats), midi=event.pitch)
            if event.pitch is not None:
                state = next(played)
                units = measures(previous, state)._asdict()
                for key, value in units.items():
                    total[key] += value
                row.update(state._asdict(), units=units)
                if event.string is not None:
                    row["pinned_string"] = event.string
                previous = state
            performance.append(row)
        routes.append(dict(cost=cost, units=total, events=performance))
    return dict(tuning=tuning, frets=frets, span=span, transpose=transpose,
                weights=weights._asdict(), routes=routes)


def render(data):
    tuning = data["tuning"]
    weights = data["weights"]
    print(f"Open strings {len(tuning)} → 1: {' '.join(tuning)}  •  "
          f"frets 0–{data['frets']}  •  span {data['span']}  •  transpose {data['transpose']:+}")
    for index, route in enumerate(data["routes"], 1):
        units = route["units"]
        terms = " + ".join(f"{units[key]} {key} × {w}" for key, w in weights.items())
        print(f"\nRoute {index}  |  cost {route['cost']} = {terms}")
        for bar, group in itertools.groupby(route["events"], key=lambda event: event["bar"]):
            rows = list(group)
            for offset in range(0, len(rows), 16):
                part = rows[offset:offset + 16]
                widths = [max(3, len(e["note"]), len(e["beats"])) + 1 for e in part]
                print(f"\nBar {bar}" + (" (continued)" if offset else ""))
                def line(label, values, fill=" "):
                    cells = (str(value).center(w, fill) for w, value in zip(widths, values))
                    print(f"{label:>7} |" + "".join(cells) + "|")
                line("note", (e["note"] for e in part))
                line("beats", (e["beats"] for e in part))
                for s, note in enumerate(reversed(tuning), 1):
                    line(f"{s} {note}", (e["fret"] if e.get("string") == s else "-" for e in part), "-")
                line("pos", (e.get("position", "·") for e in part))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", help="melody file, or - to read stdin")
    parser.add_argument("--tuning", default="E2,A2,D3,G3,B3,E4",
                        help="comma-separated open pitches in physical order, string N to 1")
    parser.add_argument("--frets", type=int, default=19, help="highest fret inclusive, 0..36")
    parser.add_argument("--span", type=int, default=4, help="reachable consecutive frets, 1..8")
    parser.add_argument("--routes", type=int, default=3, help="number of distinct tabs, 1..12")
    parser.add_argument("--transpose", type=int, default=0, help="written to sounding semitones")
    for name, default in Weights()._asdict().items():
        parser.add_argument("--" + name, type=int, default=default, help=f"{name} cost per unit (default {default})")
    parser.add_argument("--format", choices=("tab", "json", "musicxml"), default="tab")
    parser.add_argument("--pick", type=int, help="MusicXML route number to export (1..12; default 1)")
    args = parser.parse_args()
    try:
        if not 0 <= args.frets <= 36 or not 1 <= args.span <= 8 or not 1 <= args.routes <= 12:
            raise ValueError("use frets 0..36, span 1..8 and routes 1..12")
        if args.pick is not None and (args.format != "musicxml" or not 1 <= args.pick <= 12):
            raise ValueError("--pick accepts 1..12 with --format musicxml")
        tuning = [token.strip() for token in args.tuning.split(",")]
        if not 1 <= len(tuning) <= 12:
            raise ValueError("use one to twelve strings")
        weights = Weights(args.shift, args.cross, args.reach)
        if min(weights) < 0:
            raise ValueError("cost weights must be nonnegative")
        source = sys.stdin.read() if args.score == "-" else Path(args.score).read_text(encoding="utf-8")
        route_count = (args.pick or 1) if args.format == "musicxml" else args.routes
        data = report(read_score(source, args.transpose), tuning, args.frets, args.span,
                      weights, route_count, args.transpose)
        if args.format == "musicxml":
            print(export_xml(data, args.pick or 1))
        elif args.format == "json":
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            render(data)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"fretwalk: {exc}\n")


if __name__ == "__main__":
    main()
