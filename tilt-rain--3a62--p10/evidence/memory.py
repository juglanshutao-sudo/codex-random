"""Four matched turns. Compile onto one ledger and one mastering pass."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tube import simulate, write_audio, write_ledger, read_ledger, stereo, RATE, TICK

TURN = .825
EPISODE = 2
SPACING = 2.6


def make():
    rows = []
    montage = []
    for index, (past, reset) in enumerate([(65,False),(65,True),(-65,False),(-65,True)]):
        s = dict(duration=EPISODE, grains=1, seed=22,
                 gesture=[[0,past],[.8,past],[TURN,-65],[2,-65]])
        events = simulate(s,.38,round(TURN*TICK) if reset else None)
        offset = round(index*SPACING*RATE)
        montage.extend([(k+offset,*e) for k,*e in events])
        after = next(e for e in events if e[0]/RATE >= TURN)
        rows.append(dict(past_angle=past, reset=reset, start_s=round(index*SPACING,3),
                         turn_s=round(index*SPACING+TURN,3),
                         first_post_turn_s=round((offset+after[0])/RATE,4),
                         first_station=after[2], first_direction=after[3],
                         events=[[round(k/RATE,4),p,d] for k,_,p,d,_ in events]))
    return rows, montage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the experiment")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output directory")
    rows, montage = make()
    args.output.mkdir()
    (args.output/"turns.json").write_text(json.dumps(rows, indent=2)+"\n")
    ledger = args.output/"contacts.tsv"
    write_ledger(ledger,dict(seed=22,grains=1,duration=3*SPACING+EPISODE),montage)
    write_audio(args.output/"memory.flac",stereo(*read_ledger(ledger)))


if __name__ == "__main__":
    main()
