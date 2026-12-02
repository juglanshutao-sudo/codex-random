"""Create shareable acoustic measurements from authors' event times and recordings."""
import csv
import sys
from pathlib import Path

from acoustics import NAMES, event, read_wav

BASE = Path(__file__).resolve().parent


def extract(cache, output):
    sources = list(csv.DictReader((BASE/'data/sources.csv').open()))
    counts = {"annotations": 0, "not_hit": 0, "silent": 0, "outside": 0, "saved": 0}
    with output.open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["id","recording","group","seconds","anchor","label",*NAMES])
        for source in sources:
            sid = source["id"]
            x = read_wav(cache/(sid+".wav"))
            for n,line in enumerate((cache/(sid+".txt")).read_text().splitlines(),1):
                ts,label,action,_ = line.split()
                counts["annotations"] += 1
                if action != "hit" or label == "None":
                    counts["not_hit"] += 1
                    continue
                try:
                    anchor,_,v = event(x,float(ts))
                except ValueError as err:
                    key = "outside" if "outside" in str(err) else "silent"
                    counts[key] += 1
                    continue
                w.writerow([f"{sid}@{n}",sid,sid[:10],ts,f"{anchor:.6f}",label,*v])
                counts["saved"] += 1
    return counts


if __name__ == "__main__":
    print(extract(Path(sys.argv[1]), Path(sys.argv[2])))
