"""Reconstruct the published textures one pixel at a time without importing the producer."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def inspect(root, name):
    bundle = root / "examples" / name
    trace = json.loads((bundle / "trace.json").read_text())
    source = Image.open(root / "samples" / f"{name}.png").convert("RGB")
    W, H = trace["settings"]["width"], trace["settings"]["height"]
    canvas = Image.new("RGB", (W, H))
    front = canvas.load()
    baseline = canvas.copy()
    plain = baseline.load()
    src = source.load()
    labels = np.full((H, W), -1)
    overlaps = trace["settings"]["overlap"]
    for i, step in enumerate(trace["placements"]):
        x, y = step["xy"]
        sx, sy = step["source_xy"]
        nx, ny = step["naive_xy"]
        w, h = step["size"]
        cut = step["cut"]
        join, vertical, horizontal = cut["join"], cut["vertical"], cut["horizontal"]
        path = { (col, row) for row, col in enumerate(vertical, join) }
        path.update((col, row) for col, row in enumerate(horizontal, join))
        path_cost = 0
        match_cost = 0
        for j in range(h):
            for k in range(w):
                incoming = src[sx+k, sy+j]
                old = front[x+k, y+j]
                if (x and k < overlaps) or (y and j < overlaps):
                    ssd = sum((a-b)**2 for a,b in zip(old, incoming))
                    match_cost += ssd
                    if (k,j) in path:
                        path_cost += ssd
                plain[x+k,y+j] = src[nx+k, ny+j]
                old_region = ((k < join and j < join)
                              or (vertical and j >= join and k < vertical[j-join])
                              or (horizontal and k >= join and j < horizontal[k-join]))
                if not old_region:
                    front[x+k, y+j] = incoming
                    labels[y+j,x+k] = i
        assert path_cost == cut["ssd"]
        assert match_cost == step["chosen_ssd"]
    colors = np.asarray(canvas, dtype=int)
    edge = np.zeros((H,W), bool)
    edges = total = 0
    for j in range(H):
        for k in range(W):
            for a,b in ((k-1,j),(k,j-1)):
                if a >= 0 and b >= 0 and labels[b,a] != labels[j,k]:
                    edges += 1
                    total += abs(colors[j,k]-colors[b,a]).sum()
                    edge[j,k] = True
    assert np.all(labels >= 0)
    assert edges == trace["quilt"]["junction_edges"]
    assert total == trace["quilt"]["junction_abs_rgb_sum"]
    for n, made in (("quilt",canvas),("naive",baseline)):
        with Image.open(bundle / f"{n}.png") as saved:
            assert saved.size == (W,H) and saved.convert("RGB").tobytes() == made.tobytes()
    with Image.open(bundle / "seams.png") as saved:
        overlay = np.array(saved)
        assert np.array_equal(np.all(overlay == (255,192,63), axis=2), edge)
        assert np.array_equal(overlay[~edge], (0.74 * colors[~edge]).astype(np.uint8))
    print(name, len(trace["placements"]), W, H, edges, int(edge.sum()),
          round(total/(3*edges),4), hashlib.sha256(canvas.tobytes()).hexdigest())


if __name__ == "__main__":
    project = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    for sample in ("gravel","grass","brick"):
        inspect(project, sample)
