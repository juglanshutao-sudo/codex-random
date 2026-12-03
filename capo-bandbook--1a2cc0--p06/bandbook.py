"""Generate two editable ChordPro files and an offline, printable rehearsal book."""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile

from chordbook import ChartError, arrange, parse
from page import make_page


def publish(out, files):
    if out.exists():
        raise ChartError(f"output path already exists: {out}; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".bandbook-", dir=out.parent))
    try:
        for name, text in files.items():
            (stage / name).write_text(text, encoding="utf-8")
        stage.rename(out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 ChordPro file, or - for standard input")
    parser.add_argument("output", type=Path, help="new directory for the three files")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--key", help="target sounding key, e.g. Eb or F#m")
    choice.add_argument("--transpose", type=int, default=0, help="semitones relative to original sounding key")
    parser.add_argument("--capo", type=int, required=True, help="target guitar capo fret, 0–11")
    parser.add_argument("--source-key", help="written key if absent from source")
    args = parser.parse_args(argv)
    try:
        text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        source = parse(text, args.source_key)
        concert, guitar = arrange(source, args.key, args.transpose, args.capo)
        files = {"concert.cho":concert, "guitar.cho":guitar, "rehearsal.html":make_page(concert, guitar)}
        publish(args.output, files)
        print(f"{source.meta.get('title', 'Untitled chart')} · written {source.key}, original capo {source.capo}")
        print(f"Concert {parse(concert).key} · guitar {parse(guitar).key}, capo {args.capo}")
        print(args.output / "rehearsal.html")
    except (ChartError, OSError, UnicodeError) as exc:
        parser.exit(2, f"bandbook: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
