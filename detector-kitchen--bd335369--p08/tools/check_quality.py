"""Exercise quality reporting under partial coverage, missing temperatures and extrapolation."""
from pathlib import Path
import json
import shutil
import tempfile

import numpy as np
from verify import ROOT, run
from primary_fits import read_image, write_image
from cfits_check import read


def main():
    with tempfile.TemporaryDirectory(prefix="quality-check-") as tmp:
        work = Path(tmp)
        frames = work/"frames"
        shutil.copytree(ROOT/"examples/synthetic", frames)
        for i in [1, 2, 3]:
            path = frames/f"bias-{i}.fits"
            a, h = read_image(path)
            if i < 3:
                a[0,0] = np.nan
            path.unlink()
            metadata = {k: h[k] for k in ("EXPTIME", "FILTER", "INSTRUME")}
            if i < 3:
                metadata["CCD-TEMP"] = -15.0 + i/10
            write_image(path, a, metadata=metadata)
        out = work/"quality"
        run(frames/"manifest.json", out, (0, 0))
        q = json.loads((out/"quality.json").read_text())
        assert q["masters"]["bias"]["pixels_by_contributor_count"] == {"0":2, "1":1, "3":765}
        assert q["masters"]["bias"]["single_contributor_pixels"] == 1
        h = q["conditions"]["bias"]
        assert h["ccd_temperature_c_range"] == [-14.9,-14.8] and h["missing_ccd_temperature"] == 1
        assert [item["exposure_position"] for item in q["science"]] == ["within", "above"]
        for s in q["science"]:
            mask = read(out / (s["prefix"] + "-mask.fits"))[0].astype(np.uint8)
            assert s["invalid"] == np.count_nonzero(mask)
            for bit, n in s["mask_bit_pixel_counts"].items():
                assert n == np.count_nonzero(mask & int(bit))
        print("Partial stack at (0,0): 1 of 3 bias frames. Contributor histogram:",q["masters"]["bias"]["pixels_by_contributor_count"])
        print("2 known temperatures, 1 missing:",h["ccd_temperature_c_range"])
        print("Dark training 10..35 s: 20 s within, 40 s above; overlapping bit counts match CFITSIO.")
        real = json.loads((ROOT/"evidence/palomar/quality.json").read_text())
        assert real["science"][0]["mask_bit_pixel_counts"]["16"] == 74
        print("Palomar: dark 2016-03-13, science 2016-01-16; dark temperature missing in all 3 frames.")
        print("Palomar nearest-dark exposure factor:",real["science"][0]["scale_to_nearest_dark_exposure"])


if __name__ == "__main__":
    main()
