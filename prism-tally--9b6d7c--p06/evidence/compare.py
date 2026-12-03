"""Observable what-if deltas; run from the project root."""
import csv
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory import estimate


def read(path):
    with open(path, encoding="utf8", newline="") as stream:
        return list(csv.reader(stream))


def write(path, rows):
    with path.open("w", newline="", encoding="utf8") as stream:
        csv.writer(stream).writerows(rows)


def run(label, points, trees, policy):
    with tempfile.TemporaryDirectory() as temp:
        p, t = Path(temp) / "p.csv", Path(temp) / "t.csv"
        write(p, points)
        write(t, trees)
        result = estimate(p, t, policy)
    target = result["trees"][1]
    print(f"{label},{target['decision']},{target['weight']:g},{target['limit_ft']:.6f},"
          f"{result['stand']['ba_ft2_ac']:.6f},{result['stand']['tpa']:.6f}")


if __name__ == "__main__":
    p, t = read("examples/points.csv"), read("examples/trees.csv")
    print("case,R01_02_decision,R01_02_weight,limit_ft,stand_ba_ft2_ac,stand_tpa")
    run("surveyed_three_points", p, t, "half")
    run("wrong_drop_empty_R03", p[:-1], t, "half")
    run("whole_weight_on_touch", p, t, "in")
    run("zero_weight_on_touch", p, t, "out")
    for index, value, name in [(3, "12", "increase_dbh_to_12_in"),
                               (5, "35", "move_out_to_35_slope_ft"),
                               (5, "34", "move_in_to_34_slope_ft")]:
        changed = [row[:] for row in t]
        changed[2][index] = value
        run(name, p, changed, "half")
    run("add_surveyed_empty_R04", p + [["R04", "10"]], t, "half")
