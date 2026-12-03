"""Prepare an anonymous two-pass listening folder for the four matched conditions."""
import argparse
import csv
from pathlib import Path
import shutil
import tempfile

CARDS = ("fast-02", "fast-12", "slow-02", "slow-12")
# Four Williams orders balance the first position and each ordered adjacent pair.
ORDERS = ((0,1,3,2), (1,2,0,3), (2,3,1,0), (3,0,2,1))


def prepare(number, dest):
    if number < 1 or dest.exists():
        raise ValueError("use a positive session number and a new destination")
    order = ORDERS[(number-1) % 4]
    tracks = [CARDS[i] for i in (*order, *reversed(order))]
    source = Path(__file__).resolve().parent / "release/cards"
    with tempfile.TemporaryDirectory(dir=dest.parent) as temporary:
        output = Path(temporary) / "booklet"
        output.mkdir()
        with (output/"notes.csv").open("w",newline="",encoding="utf-8") as notes, \
             (output/"open-after-listening.csv").open("w",newline="",encoding="utf-8") as key:
            diary, mapping = csv.writer(notes), csv.writer(key)
            diary.writerow(("trial","last_two_seconds","comment"))
            mapping.writerow(("trial","pass","condition"))
            playlist = []
            for index, card in enumerate(tracks, 1):
                name = f"listen-{index:02d}.flac"
                shutil.copyfile(source / (card+".flac"),output/name)
                playlist.append(name)
                diary.writerow((index,"",""))
                mapping.writerow((index,1 if index<=4 else 2,card))
            (output/"play.m3u").write_text("\n".join(playlist)+"\n",encoding="utf-8")
        output.rename(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session",type=int,help="1–4 select balanced orders; cycle for later sessions")
    parser.add_argument("destination",type=Path,help="new directory under an existing parent")
    args = parser.parse_args()
    try:
        prepare(args.session,args.destination)
    except (ValueError,OSError) as exc:
        parser.exit(2,str(exc)+"\n")
