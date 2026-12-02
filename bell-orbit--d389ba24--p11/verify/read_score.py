"""Optional independent semantic readback with music21 9.9.1."""
import argparse
import csv
from pathlib import Path
from music21 import converter

def check(bundle):
    score=converter.parse(bundle/'score.musicxml', forceSource=True)
    with (bundle/'events.csv').open() as f:
        rows=list(csv.DictReader(f))
    count=0
    for part in score.parts:
        concert=part.toSoundingPitch().stripTies()
        got=[(n.offset*480,n.quarterLength*480,n.pitch.midi) for n in concert.flatten().notes]
        expected=[tuple(int(r[k]) for k in ('start_tick','duration_ticks','pitch')) for r in rows if r['track']==part.partName]
        if got!=expected:
            raise ValueError(f"{part.partName}: got {got}, expected {expected}")
        count+=len(got)
    if count!=len(rows):
        raise ValueError("Missing or extra notation notes")
    print(f"{len(score.parts)} parts, {count} notes match onset, duration and concert pitch")

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('bundle',type=Path)
    check(cli.parse_args().bundle)
