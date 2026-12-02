"""Closed-form cross-section volume and area, independent of the clipping algorithm."""
import json
from math import sqrt
from pathlib import Path
from model import build


def run():
    design = json.loads((Path(__file__).resolve().parents[1]/"examples/locked-wedge.json").read_text())
    rows = []
    for table_height in (-0.75, -0.25, 0., 0.5, 0.875):
        for width in (1., 2., 7.):
            design["blank_mm"] = [width, 2., 2.]
            design["tiers"][0]["offset_mm"] = table_height
            step = build(design)["steps"][-1]
            # Solid is a triangular prism. At z=-1 its Y width is h+1,
            # and the width shrinks linearly to zero at z=h.
            height = table_height+1
            expected_volume = width*height**2/2
            expected_area = width*height*sqrt(2.)
            expected_offset = (table_height-1)/sqrt(2.)
            assert step["target_xyz_mm"] == [width/2,-1.,table_height]
            assert abs(step["volume_mm3"]-expected_volume) < 2e-13
            assert abs(step["cap_area_mm2"]-expected_area) < 2e-13
            assert abs(step["offset_mm"]-expected_offset) < 2e-14
            rows.append(dict(width_mm=width,table_z_mm=table_height,
                             target_mm=step["target_xyz_mm"],expected_offset_mm=expected_offset,
                             actual_offset_mm=step["offset_mm"],expected_area_mm2=expected_area,
                             actual_area_mm2=step["cap_area_mm2"],expected_volume_mm3=expected_volume,
                             actual_volume_mm3=step["volume_mm3"],erased=step["erased"]))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
