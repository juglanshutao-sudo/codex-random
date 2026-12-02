"""Independent two-point test. Run from any directory."""
import csv
import math
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "data/omega44006.csv"
with path.open() as stream:
    table = {}
    for row in csv.DictReader(stream):
        raw = row["printed_resistance"]
        table[int(row["temp_c"])] = float(raw.rstrip("K")) * (1000 if raw.endswith("K") else 1)
r0, r1 = table[0], table[50]
beta = math.log(r0/r1) / (1/273.15 - 1/323.15)
print("temp_c,nominal_ohm,beta_0_50_c,adi_published_sh_c")
for temp in (-20, 0, 25, 50, 75, 100):
    r = table[temp]
    x = math.log(r)
    tb = 1/(1/273.15 + math.log(r/r0)/beta) - 273.15
    ts = 1/(0.001032 + 0.0002387*x + 0.0000001580*x**3) - 273.15
    print(f"{temp},{r:g},{tb:.6f},{ts:.6f}")
