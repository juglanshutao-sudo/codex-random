"""Inspect the source DEM crop and record independent control samples (NumPy)."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

source = Path(sys.argv[1])
with np.load(source) as archive:
    crop = archive["elevation"][50:66, 20:44]
    print(json.dumps({
        "file": source.name,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "slice_zero_based": "elevation[50:66,20:44]",
        "shape": list(crop.shape),
        "row_order": "north to south",
        "range": [int(crop.min()), int(crop.max())],
        "original_heights": {f"{r},{c}": int(crop[r,c]) for r,c in [(0,0),(2,10),(8,11),(15,23)]},
        "north_first_ascii_sha256": hashlib.sha256(
            "".join(" ".join(map(str,row)) + "\n" for row in crop).encode("ascii")
        ).hexdigest(),
    }, indent=2))
