"""Reproduce the demo CSV from the four published eba24a numerical columns."""
import csv
import math
from pathlib import Path
import sys

data = Path(__file__).resolve().parents[1] / "examples/eba24a_directions.txt"
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow("specimen,method,step,x_north,y_east,z_down,quality,reason".split(","))
for line in data.read_text().splitlines():
    level, magnitude, dec, inc = map(float, line.split())
    d, i = map(math.radians, (dec, inc))
    vector = [magnitude*math.cos(i)*math.cos(d), magnitude*math.cos(i)*math.sin(d),
              magnitude*math.sin(i)]
    out.writerow(["eba24a", "AF_mT", format(level,"g"), *map(repr, vector), "good", ""])
