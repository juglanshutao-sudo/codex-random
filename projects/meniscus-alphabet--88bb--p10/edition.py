"""Print a vector-PDF poetry edition and its SI-derived capillary height table."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
from itertools import groupby
import sys
import tempfile
from capillary import rise_mm, sag_mm
from printmaker import PALETTES, print_pdf, print_strips

HERE = Path(__file__).resolve().parent
LIQUID_KEYS = ("surface_tension_n_m", "density_kg_m3", "gravity_m_s2")


def number(n, field, low, high):
    if type(n) not in (float, int) or not low <= n <= high or not math.isfinite(n):
        raise ValueError(f"{field} must be a finite number in [{low:g}, {high:g}]")
    return n


def array(values, field, low, high):
    if not isinstance(values, list) or not low <= len(values) <= high:
        raise ValueError(f"{field} must contain {low} to {high} entries")
    return values


def exact_keys(obj, fields, field):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        raise ValueError(f"{field} requires exactly {', '.join(fields)}")


def line(value, field, cap):
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        raise ValueError(f"{field} needs 1 to {cap} characters")
    if not value.isascii() or not value.isprintable() or value != " ".join(value.split()):
        raise ValueError(f"{field} needs printable ASCII with single spaces between words")
    return value


def validate_levels(levels):
    for n in array(levels, "reservoirs_mm", 1, 12):
        number(n, "reservoir level (mm)", -100, 100)
    if any(b <= a for a,b in zip(levels, levels[1:])):
        raise ValueError("reservoirs must increase strictly between exposures")


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate score field {key}")
        obj[key] = value
    return obj


def validate(score):
    exact_keys(score, ["edition","liquid","reservoirs_mm","movements"], "score")
    line(score["edition"], "edition", 48)
    fluid = score["liquid"]
    exact_keys(fluid, LIQUID_KEYS, "liquid")
    for key, (lo, hi) in zip(LIQUID_KEYS, ((.001,1),(100,20000),(.1,30))):
        number(fluid[key], key, lo, hi)
    validate_levels(score["reservoirs_mm"])
    for m in array(score["movements"], "movements", 1, 8):
        exact_keys(m, ["title","air","water","radii_mm","angles_deg","pigment"], "movement")
        line(m["title"], "title", 40)
        air = line(m["air"], "air", 84).split()
        wet = line(m["water"], "water", 84).split()
        count = len(array(air, "words in the air line", 3, 10))
        if len(wet) != count or any(len(w)>12 for w in air+wet):
            raise ValueError("pair the lines word for word, with at most 12 characters per word")
        for key, lo, hi in (("radii_mm",.05,2.5), ("angles_deg",0,180)):
            for value in array(m[key], key, count, count):
                number(value, key, lo, hi)
        if not isinstance(m["pigment"],str) or m["pigment"] not in PALETTES:
            raise ValueError("pigment must be one of " + ", ".join(PALETTES))
    return score


def solve(score, selected, levels):
    fluid = [score["liquid"][k] for k in LIQUID_KEYS]
    plates = []
    for index, move in enumerate(score["movements"], 1):
        if selected is not None and selected != index:
            continue
        for state, level in enumerate(levels):
            rows = []
            for i,(dry,wet,r,a) in enumerate(zip(move["air"].split(), move["water"].split(), move["radii_mm"], move["angles_deg"]), 1):
                rise = rise_mm(r,a,*fluid)
                rows.append({
                    "plate":len(plates)+1, "movement":index, "title":move["title"],
                    "exposure":state+1, "column":i, "air_word":dry, "water_word":wet,
                    "reservoir_mm":level, "radius_mm":r, "contact_angle_deg":a,
                    "rise_mm":rise, "surface_mm":level+rise, "wall_sag_mm":sag_mm(r,a,1),
                })
            plates.append((move,state,rows))
    return plates


def linear_reading(score, plates):
    lines = [score["edition"], ""]
    for movement_id, records in groupby(plates, key=lambda item:item[2][0]["movement"]):
        group = list(records)
        movement = group[0][0]
        levels = ", ".join(f"{rows[0]['reservoir_mm']:+g}" for _,_,rows in group)
        lines.extend([f"{movement_id:02d}  {movement['title']}",
                      "Air     "+movement["air"], "Water   "+movement["water"],
                      "Reservoir levels (mm)   "+levels,""])
    return "\n".join(lines)+"\n"


def write_output(directory, score, selected, levels):
    plates = solve(score, selected, levels)
    directory.parent.mkdir(parents=True, exist_ok=True)
    if directory.exists():
        raise ValueError(f"output already exists: {directory}. Choose a new output directory.")
    with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
        stage = Path(temp) / "print"
        stage.mkdir()
        print_pdf(stage/"plates.pdf", score, levels, plates)
        print_strips(stage/"reading-strips.pdf", score, plates)
        (stage/"reading.txt").write_text(linear_reading(score, plates), encoding="utf-8")
        with (stage/"heights.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(plates[0][2][0]))
            writer.writeheader()
            for _,_,rows in plates:
                for row in rows:
                    writer.writerow({k:format(v,".10g") if isinstance(v,float) else v for k,v in row.items()})
        # Directory hand-off keeps the numerical and printable editions together.
        os.rename(stage, directory)
    return len(plates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, default=HERE/"score.json", help="editable pair/geometry score")
    parser.add_argument("--out", type=Path, required=True, help="new directory for the PDFs, linear reading and height table")
    parser.add_argument("--movement", type=int, help="one movement by its 1-based index")
    parser.add_argument("--levels", help="increasing bath heights in mm, e.g. --levels=-10,0,15")
    args = parser.parse_args()
    try:
        score = validate(json.loads(args.score.read_text(encoding="utf-8"), object_pairs_hook=unique))
        levels = score["reservoirs_mm"] if args.levels is None else [float(n) for n in args.levels.split(",")]
        validate_levels(levels)
        if args.movement is not None:
            number(args.movement, "--movement", 1, len(score["movements"]))
        count = write_output(args.out, score, args.movement, levels)
    except (ValueError, OSError) as err:
        parser.exit(2, f"edition: {err}\n")
    print(f"{count} plate(s), reading strips and height table in {args.out}")


if __name__ == "__main__":
    main()
