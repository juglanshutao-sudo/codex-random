"""Use independently generated documents plus fixed code revisions to stress anchor selection."""
import csv
import io
import json
from pathlib import Path
import random
from statistics import median
from anchor_diff import compare, read_lines

ROOT = Path(__file__).resolve().parent


def corpus():
    for fraction in (0, 25, 50, 75, 100):
        for seed in range(12):
            rng = random.Random(1709 + seed)
            original = [f"scene-{seed}-{i}\n" if rng.randrange(100) < fraction
                        else f"cue-{rng.randrange(4)}\n" for i in range(72)]
            revised = original[:]
            position = rng.randrange(4, 21)
            moved = revised[position:position+12]
            del revised[position:position+12]
            revised[40:40] = moved
            revised[7:10] = ["edit\n", f"edit-{seed}\n"]
            yield f"move-{fraction}", str(seed), original, revised
    for n in (1, 2, 4, 16, 64, 256):
        yield "crossing", str(n), ["marker"]+["r"]*n, ["r"]*n+["marker"]
    yield "sequence-counterexample", "0", list("aaaa"), list("abaa")
    for name in ("bearings", "ledger"):
        yield "real-revision", name, read_lines(ROOT/f"examples/revisions/{name}.before.txt"), read_lines(ROOT/f"examples/revisions/{name}.after.txt")


def reports():
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(["family","case","anchor_count","anchor_edits","optimal_edits","sequence_edits","anchor_cells","full_cells"])
    results = {}
    for family, case, source, target in corpus():
        r = compare(source, target)["methods"]
        anchor, full, sequence = (r[k] for k in ("anchor", "full", "sequence"))
        values = [anchor["edits"], full["edits"], sequence["edits"], anchor["work"]["dp_cells"], full["work"]["dp_cells"]]
        writer.writerow([family, case, anchor["work"]["anchors"], *values])
        results.setdefault(family, []).append(values)
    summary = {k:dict(cases=len(v), nonoptimal_anchor=sum(a>b for a,b,*_ in v),
                      nonoptimal_sequence=sum(c>b for a,b,c,*_ in v),
                      worst_anchor_extra=max(a-b for a,b,*_ in v),
                      median_cell_ratio=median(c/d for _,_,_,c,d in v)) for k,v in results.items()}
    return data.getvalue(), summary


if __name__ == "__main__":
    print(reports()[0], end="")
