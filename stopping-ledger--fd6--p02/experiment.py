#!/usr/bin/env python3
"""Reproduce the registered 15 conditions, first-crossing masses and path demonstration."""
import argparse
from pathlib import Path
from ledger import evaluate, replay, schedule, write_rows

STUDY_PATH = "1111111101" + "0010010100" + "1100101011"*8


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    out = parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    summaries, details = [], []
    for p in (.01,.1,.5,.9,.99):
        for label, first, every in (("final",100,1),("tenth",10,10),("all",10,1)):
            r, rows = evaluate(p,.05,schedule(100,first,every))
            summaries.append(dict(cadence=label, **r))
            details.extend(dict(cadence=label,p=p,**row) for row in rows)
    (out/"path.txt").write_text(STUDY_PATH+"\n",encoding="utf-8")
    for filename, rows in (("conditions.csv",summaries), ("crossings.csv",details),
                           ("trajectory.csv",replay(STUDY_PATH,.5,.05,schedule(100,10,1)))):
        with (out/filename).open("w",newline="",encoding="utf-8") as stream:
            write_rows(stream,rows)
    print(f"{len(summaries)} conditions, {len(details)} scheduled-look rows, 91 path looks")


if __name__ == "__main__":
    main()
