"""Independent, scalar three-region check for the pilot."""
import json
from math import sqrt
from pathlib import Path


def contrast(n_peak, w_peak, n_valley, w_valley):
    pooled = (n_peak + n_valley) / (w_peak + w_valley)
    if pooled == 0:
        return 0
    return (n_peak / w_peak - n_valley / w_valley) / sqrt(pooled * (1/w_peak + 1/w_valley))


if __name__ == "__main__":
    sample = json.loads(Path("demo/v0_input.json").read_text())
    score = min(contrast(sample[side+"_count"], sample[side+"_width"],
                         sample["valley_count"], sample["valley_width"]) for side in ("left","right"))
    assert abs(score - 3 / sqrt(7/3)) < 1e-12
    assert contrast(0, 4, 0, 2) == 0 and contrast(4, 4, 2, 2) == 0
    print(json.dumps({"score":score,"expected":"3 / sqrt(7/3)","empty":0,"equal_rate":0}))
