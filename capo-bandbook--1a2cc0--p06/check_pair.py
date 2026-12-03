"""Compare two ChordPro exports after subsequent edits, including slash bass and lyric anchors."""
import argparse
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

from chordbook import BRACKET, COMMENTS, ChartError, parse, pitch, plain, split_chord


@dataclass(frozen=True)
class Sound:
    root: int
    quality: str
    bass: int | None
    optional: bool


def concert_pitch(label, capo):
    parts = split_chord(label)
    if parts is None:
        return label
    root, quality, bass, optional = parts
    return Sound((pitch(root) + capo) % 12, plain(quality),
                 (pitch(bass) + capo) % 12 if bass else None, optional)


def content_lines(song):
    for number, line in enumerate(song.lines, 1):
        if line.kind not in {"key", "capo"}:
            yield number, line


def compare_parts(concert, guitar):
    """Compare parsed exports directly in sounding pitch classes, without re-transposing."""
    if concert.capo:
        raise ChartError("concert chart must specify capo 0 or omit capo")
    if concert.key.mode != guitar.key.mode or pitch(concert.key.tonic) != (pitch(guitar.key.tonic) + guitar.capo) % 12:
        raise ChartError(f"sounding key mismatch: {concert.key} vs {guitar.key} with capo {guitar.capo}")
    roots, basses = 0, 0
    for left, right in zip_longest(content_lines(concert), content_lines(guitar)):
        if left is None or right is None:
            raise ChartError("different number of content lines")
        n, a = left
        m, b = right
        where = f"concert line {n}, guitar line {m}"
        if a.kind != b.kind:
            raise ChartError(f"{where}: different line types")
        if a.kind != "lyric" and a.kind not in COMMENTS:
            if (a.value, a.raw if a.kind in {"blank","remark"} else "") != (b.value, b.raw if b.kind in {"blank","remark"} else ""):
                raise ChartError(f"{where}: different metadata, section or source note")
            continue
        aa, bb = (a.raw, b.raw) if a.kind == "lyric" else (a.value, b.value)
        if BRACKET.split(aa)[::2] != BRACKET.split(bb)[::2]:
            raise ChartError(f"{where}: different lyrics, cue text or chord anchors")
        for index, (la, lb) in enumerate(zip(BRACKET.findall(aa), BRACKET.findall(bb)), 1):
            x, y = concert_pitch(la, 0), concert_pitch(lb, guitar.capo)
            if x != y:
                if isinstance(x, Sound) and isinstance(y, Sound):
                    field = next(name for name in ("root","quality","bass","optional") if getattr(x,name) != getattr(y,name))
                else:
                    field = "annotation"
                raise ChartError(f"{where}, chord {index}: {field} differs ([{la}] / [{lb}])")
            if isinstance(x, Sound):
                roots += 1
                basses += x.bass is not None
    return f"Matched {roots} chord roots and {basses} slash basses; lyrics, chord positions, cues and sections agree."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("concert", type=Path)
    parser.add_argument("guitar", type=Path)
    args = parser.parse_args()
    try:
        print(compare_parts(parse(args.concert.read_text(encoding="utf-8-sig")),
                            parse(args.guitar.read_text(encoding="utf-8-sig"))))
    except (ChartError, OSError, UnicodeError) as exc:
        parser.exit(2, f"check_pair: {exc}\n")


if __name__ == "__main__":
    main()
