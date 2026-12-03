"""Run from the project root. Spike: how much does the pH ceiling move the endpoint?"""
import csv
from statistics import linear_regression

with open("examples/hansen.csv") as stream:
    rows = [(float(p["acid_counts"]) / 800, float(p["pH"])) for p in csv.DictReader(stream)]
for ceiling in (3.5, 3.8, 4.2, 5.5):
    pts = [(v, (100 + v) * 10**(-ph)) for v, ph in rows if ph <= ceiling]
    x, y = zip(*pts)
    m, b = linear_regression(x, y)
    endpoint = -b / m
    concentration = 1000 * endpoint * 1.60 * 1.01 / 100
    print(f"ceiling={ceiling:.1f} n={len(x)} endpoint={endpoint*800:.3f} counts, {concentration:.6f} meq/L")
