"""Compare metadata and a deterministic design-space sweep to independent FontTools."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import fontTools
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cabinet import inspect_font, map_location


def run():
    path = ROOT / "fixtures/NotoSansArmenian-VF.ttf"
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    assert digest == "0870908d8318435a5daf1cd280ae15063f990cd9ad60f3e94c734ce9e1ffef71"
    r = inspect_font(data)
    assert r["findings"] == []
    with TTFont(path) as font:
        fv = font["fvar"]
        assert len(r["axes"]) == len(fv.axes)
        grid = []
        for a,b in zip(r["axes"], fv.axes):
            assert (a["tag"],a["minimum"],a["default"],a["maximum"],a["name_id"],a["hidden"]) == (
                b.axisTag,b.minValue,b.defaultValue,b.maxValue,b.axisNameID,bool(b.flags & 1))
            pts = font["avar"].segments[b.axisTag]
            assert a["points"] == sorted(pts.items())
            low, mid, high = b.minValue, b.defaultValue, b.maxValue
            coords = {low-100, high+100, mid}
            coords.update(low + (high-low)*i/40 for i in range(41))
            coords.update(mid+x*(high-mid if x>0 else mid-low) for x in pts)
            grid.append(sorted(coords))
        assert len(r["instances"]) == len(fv.instances)
        for a,b in zip(r["instances"], fv.instances):
            assert (a["name_id"], a["coordinates"],a["ps_name_id"]) == (
                b.subfamilyNameID,b.coordinates,None if b.postscriptNameID==65535 else b.postscriptNameID)
        labels = 0
        for ident, records in r["names"].items():
            for rec in records:
                other = font["name"].getName(ident,rec["platform"],rec["encoding"],rec["language_id"])
                assert other.toUnicode() == rec["text"]
                labels += 1
        count = 0
        error = 0
        for values in itertools.product(*grid):
            location = dict(zip((b.axisTag for b in fv.axes), values))
            expected = font.normalizeLocation(location)
            observed = map_location(r, location)
            error = max(error, *(abs(row["mapped"]-expected[row["tag"]]) for row in observed))
            count += 1
        assert error <= 1e-12
    return dict(font=path.name, sha256=digest, fonttools=fontTools.__version__,
                axes=len(r["axes"]), instances=len(r["instances"]), compared_name_records=labels,
                locations=count, axis_values=count*len(grid), max_abs_error=error, tolerance=1e-12)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
