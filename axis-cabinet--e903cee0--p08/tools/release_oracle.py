"""Audit a real release comparison using two independently decoded FontTools objects."""
import hashlib
import json
import sys
from pathlib import Path

import fontTools
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cabinet import inspect_font
from releases import compare


def run():
    paths = [ROOT / "fixtures" / version / "NotoSansArmenian-VF.ttf" for version in ["2.005", "."]]
    stamps = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
    assert stamps == ["658758b9a091df5b08feac419206c74a06e18d4125b081eecf37d9ea9ad34cc0",
                      "0870908d8318435a5daf1cd280ae15063f990cd9ad60f3e94c734ce9e1ffef71"]
    report = compare(*(inspect_font(p.read_bytes()) for p in paths))
    with TTFont(paths[0]) as old, TTFont(paths[1]) as new:
        def styles(font):
            return {tuple(sorted(i.coordinates.items())): font["name"].getDebugName(i.subfamilyNameID)
                    for i in font["fvar"].instances}
        before, after = styles(old), styles(new)
        vanished = before.keys() - after.keys()
        reported = {tuple(sorted(row["coordinates"].items())): row["before"]
                    for row in report["changed_locations"] if row["state"] == "removed"}
        assert reported == {coords: [before[coords]] for coords in vanished}
        assert all(before[k] == after[k] for k in before.keys() & after.keys())
        assert report["location_counts"] == dict(removed=len(vanished),unchanged=len(after),
                                                 relabeled=0,added=0)
        axis_drift = {}
        for row in report["curves"]:
            tag = row["tag"]
            low = min(row["bounds_before"][0], row["bounds_after"][0])-1
            high = max(row["bounds_before"][2], row["bounds_after"][2])+1
            max_delta = 0
            for i in range(1001):
                location = {tag: low+(high-low)*i/1000}
                max_delta = max(max_delta, abs(old.normalizeLocation(location)[tag] -
                                               new.normalizeLocation(location)[tag]))
            assert max_delta == row["max_abs_drift"] == 0
            axis_drift[tag] = max_delta
        return dict(fonttools=fontTools.__version__, hashes=stamps,
                    releases=[f["name"].getDebugName(5) for f in (old,new)],
                    named_location_counts=report["location_counts"],
                    removed_width_values=sorted({dict(k)["wdth"] for k in vanished}),
                    points_checked_per_axis=1001, maximum_sampled_coordinate_drift=axis_drift)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
