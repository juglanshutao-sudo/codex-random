"""Follow-up: measure how often two selectors change order when only the raster changes."""
import argparse
from pathlib import Path
from study import cases, trace, write_table

CAMERAS = [(48, 40), (96, 40), (192, 40), (192, 80)]


def winner(left, right):
    if abs(left - right) <= 1e-12:
        return "tie"
    return "lttb" if left < right else "extrema"


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    sweep = []
    for family, factor, phase, budget in cases():
        if family != "sine":
            continue
        series, _ = trace(family, factor, phase)
        indices = {m: series.select(m, budget) for m in ("lttb", "extrema")}
        paired = []
        for width, height in CAMERAS:
            scores = {m: series.scores(i, width, height) for m, i in indices.items()}
            lttb, extrema = scores["lttb"], scores["extrema"]
            paired.append(dict(factor=factor, phase=phase, budget=budget, width=width, height=height,
                               lttb_loss=lttb["pixel_loss"], extrema_loss=extrema["pixel_loss"],
                               lttb_rmse=lttb["rmse"], extrema_rmse=extrema["rmse"],
                               pixel_winner=winner(lttb["pixel_loss"], extrema["pixel_loss"])))
        baseline = next(row for row in paired if (row["width"], row["height"]) == (96, 40))
        for row in paired:
            row["opposite_winner_from_primary"] = (
                row["pixel_winner"] != "tie" and baseline["pixel_winner"] != "tie"
                and row["pixel_winner"] != baseline["pixel_winner"])
        sweep.extend(paired)
    write_table(folder / "cameras.csv", sweep)
    for width, height in CAMERAS:
        group = [r for r in sweep if (r["width"], r["height"]) == (width, height)]
        print(width, height, sum(r["opposite_winner_from_primary"] for r in group), len(group))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
