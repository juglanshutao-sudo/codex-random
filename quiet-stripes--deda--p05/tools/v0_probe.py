"""Inspect row transitions independently of the production decoder."""
import itertools
import json
import sys
from PIL import Image

with Image.open(sys.argv[1]) as source:
    row = list(source.convert("L").crop((0, source.height // 2, source.width, source.height // 2 + 1)).tobytes())
runs = [(key, len(list(group))) for key, group in itertools.groupby(p < 128 for p in row)]
print(json.dumps({"file": sys.argv[1], "width": len(row), "run_lengths": [n for _, n in runs],
                  "first_dark": next((i for i,v in enumerate(row) if v < 128), None),
                  "last_dark": next((i for i in reversed(range(len(row))) if row[i] < 128), None)}))
