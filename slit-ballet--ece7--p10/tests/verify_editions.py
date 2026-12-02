"""Independent audit of released plates. Reconstruct every pixel with Pillow alone."""
import csv
from fractions import Fraction
import json
from pathlib import Path
import sys

from PIL import Image

root = Path(sys.argv[1] if len(sys.argv)>1 else "works")
for name in ("threshold", "needle", "return"):
    folder = root/name
    recipe = json.loads((folder/"recipe.json").read_text())
    with Image.open(folder/"print.png") as print_image, Image.open(root/"the-pleated-hour.gif") as film:
        width,height=print_image.size
        assert film.n_frames == recipe["frame_count"] == 120
        assert list(film.size) == recipe["source_size"]
        with (folder/"map.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        assert len(rows) == width == recipe["scan"]["width"]
        # Resolve the editable score independently, without interpolating with NumPy.
        knots = [[Fraction(str(v)) for v in knot] for knot in recipe["scan"]["knots"]]
        assigned = [[] for i in range(film.n_frames)]
        for x, row in enumerate(rows):
            u = Fraction(x, width-1)
            a,b = next((a,b) for a,b in zip(knots,knots[1:]) if a[0]<=u<=b[0])
            f = (u-a[0])/(b[0]-a[0])
            mapping = [int((a[i]+f*(b[i]-a[i]))*scale+Fraction(1,2))
                       for i,scale in enumerate((film.n_frames-1,film.width-1,film.width-1),1)]
            assert row["filename"] == "the-pleated-hour.gif" and int(row["output_x"]) == x
            actual = [int(row[k]) for k in ("frame_index","source_x_top","source_x_bottom")]
            assert actual == mapping,(name,x,actual,mapping)
            assigned[mapping[0]].append((x,*mapping[1:]))
        check = print_image.load()
        for i, columns in enumerate(assigned):
            film.seek(i)
            source_image = film.convert("RGB")
            pixels = source_image.load()
            for x, top, bottom in columns:
                for y in range(height):
                    # The numerator form keeps half ties exact even on descending lines.
                    j = int(Fraction(top*(height-1-y) + bottom*y, height-1) + Fraction(1,2))
                    assert check[x,y] == pixels[j,y], (name,x,y,i,j)
        print(f"{name}: {len(rows)} column mappings, {width*height} RGB pixels agree")
