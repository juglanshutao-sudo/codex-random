"""Independently integrate the rounded sampling box and compare count variance."""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

p = Path(sys.argv[1])
c = json.loads((p / 'protocol.json').read_text())
raw = list(csv.DictReader((p/'raw.csv').open()))
L = c['frame']
for t in c['thicknesses']:
    def volume(d):
        r = d/2
        return L*L*t + 2*(L*L+2*L*t)*r + math.pi*(2*L+t)*r*r + 4*math.pi*r**3/3
    prob = sum(w*volume(d) for w, d in zip(c['probabilities'],c['diameters']))/c['box']**3
    obs = [int(x['count']) for x in raw if x['method']=='slab_touch' and float(x['width'])==t]
    N = c['population']
    se = math.sqrt(N*prob*(1-prob)/len(obs))
    ratio_scale = (N/c['box']**3)*(L**2*t)
    print(f't={t} analytic_ratio={N*prob/ratio_scale:.8f} sample_ratio={statistics.mean(obs)/ratio_scale:.8f} z={(statistics.mean(obs)-N*prob)/se:.3f} analytic_count_sd={se*math.sqrt(len(obs)):.4f} observed_count_sd={statistics.stdev(obs):.4f}')
