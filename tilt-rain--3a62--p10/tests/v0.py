import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tube import simulate

def trial(points, start):
    score = dict(seed=7, grains=1, duration=points[-1][0], gesture=points)
    hits = simulate(score, start)
    return [(round(h[0]/44100, 3), h[2], h[3]) for h in hits]

positive = [[0, 70], [2, 70]]
quiet = [[0, 0], [2, 0]]
flip = [[0, 70], [.62, 70], [.63, -70], [2, -70]]
results = {"positive_from_left": trial(positive, 0), "positive_from_right": trial(positive, 1),
           "flat_from_middle": trial(quiet, .32), "midflight_flip": trial(flip, 0)}
assert results["positive_from_left"][0][1:] == (1, 1)
assert not results["positive_from_right"] and not results["flat_from_middle"]
path = results["midflight_flip"]
assert any(e[2] < 0 for e in path) and path[-1][1:] == (0, -1)
print(json.dumps(results, indent=2))
