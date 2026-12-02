"""Use published group means solely to contextualize synthetic calibration coverage."""
import csv
from math import exp
from pathlib import Path
from cadence import load_model

base = Path(__file__).resolve().parent
model = load_model(base/'examples/model.json')
lower, upper = [exp(model['bands'][i]['mean_log']) for i in (0,-1)]
print(f'Synthetic component-centre range: {lower:.3f}–{upper:.3f} m/rev')
with (base/'evidence/field_means.csv').open(encoding='utf-8') as f:
    for r in csv.DictReader(f):
        ratio = 1000 / 60 * float(r['mean_speed_kmh']) / float(r['mean_cadence_rpm'])
        print(f"{r['condition']}: ratio of group means {ratio:.3f} m/rev")
