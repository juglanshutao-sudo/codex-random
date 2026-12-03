"""A one-ray physical check predating the file-based workflow."""
import json
from deep import normalize, split, evaluate

fog = normalize(dict(kind="volume", id="fog", z=0, back=2, rgba=[0, 0, .75, .75]))
sign = normalize(dict(kind="surface", id="sign", z=1, rgba=[1, 0, 0, 1]))
ray = split([fog, sign])
rgba, rows = evaluate(ray, True)
assert rgba == [.5, 0, .5, 1.0]
assert rows[0]["transmission_out"] == .5
print(json.dumps(dict(samples=len(ray), rgba=rgba, mid_transmission=rows[0]["transmission_out"])))
