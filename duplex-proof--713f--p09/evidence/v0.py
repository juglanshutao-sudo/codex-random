"""Run from project root with PYTHONPATH=."""
import math
from registration import TARGETS, fit, compensate, reflect, rigid

motion = (1.5, -0.7, 0.32)
obs = {}
for tag, (x,y) in TARGETS.items():
    u,v = rigid((x,y), *motion)
    obs[tag] = [round(u-x,2), round(v-y,2)]
fitted, res = fit(obs)
print("injected", motion, "readings rounded to 0.01mm", obs)
print("fit", fitted)
for edge in ["long", "short"]:
    distance = max(math.dist(rigid(reflect(compensate(p, edge, fitted), edge), *motion),
                             reflect(p, edge)) for p in TARGETS.values())
    print(edge, "worst reconstructed corner mm", distance)
    assert distance < 0.05
