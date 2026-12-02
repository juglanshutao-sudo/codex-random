"""Arrange a text score and compare the cost of diverging from the chosen path."""
import argparse
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from engine import VOICES, choices, connection, name_for, parse_score, solve, static_cost
from midi import midi_file


def show_notes(notes):
    return " ".join(name_for(n) for n in notes)


def arrange(source):
    tempo, events = parse_score(source)
    layers, suffix = solve(events)
    route, lines = [], ["Four-part harmony workbook", f"Tempo {tempo} quarter beats/minute",
                        "Pitch order: Bass Tenor Alto Soprano", ""]
    spent = 0
    for i, event in enumerate(events):
        prev = route[-1] if route else None
        ranked = choices(prev, suffix[i])
        remaining, notes, incoming = ranked[0]
        vert = static_cost(event, notes)
        lines.append(f"{i+1:02}  {event.chord:<7} {show_notes(notes):<18}  {Fraction(event.ticks, 480)} beat(s)")
        lines.append(f"    {len(layers[i])} legal voicings; best attainable phrase cost {spent+remaining}.")
        if prev:
            terms = connection(prev, notes)
            detail = ", ".join(f"{kind} {who} +{cost}" for kind, who, cost in terms)
            lines.append(f"    Incoming {incoming}: {detail or 'all pitches held'}.")
        if vert:
            lines.append("    Vertical +2: non-root doubled in triad.")
        for alt, voicing, edge in ranked[1:3]:
            lines.append(f"    Alternate {show_notes(voicing):<18} incoming {edge}, "
                         f"best phrase cost {spent+alt} (+{alt-remaining}).")
        spent += vert + incoming
        route.append(notes)
    lines.extend(("", f"Total cost {spent}."))
    return midi_file(tempo, events, route), "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="UTF-8 exercise file")
    parser.add_argument("output", type=Path, help="new directory for arrangement.mid and workbook.txt")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("output directory already exists; choose a new name")
        midi, workbook = arrange(args.score.read_text(encoding="utf-8"))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.output.parent) as folder:
            stage = Path(folder) / "bundle"
            stage.mkdir()
            (stage / "arrangement.mid").write_bytes(midi)
            (stage / "workbook.txt").write_text(workbook, encoding="utf-8")
            stage.rename(args.output)
        print(f"Wrote {args.output}/arrangement.mid and workbook.txt. {workbook.splitlines()[-1]}")
    except (ValueError, OSError) as error:
        parser.exit(2, f"arrange: {error}\n")


if __name__ == "__main__":
    main()
