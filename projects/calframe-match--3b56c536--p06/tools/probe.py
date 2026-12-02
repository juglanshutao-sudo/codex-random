"""V0. Inspect the two ambiguous library entries and compare common failure policies."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fits_primary import read_primary


def run():
    light, dark, flat = (read_primary(ROOT / "sample" / path) for path in
                         ["lights/night-2/L002.fit", "masters/gaps/M004.fits", "masters/gaps/M005.fits"])
    lt, dt = (float(cards["CCD-TEMP"][0]) for cards in (light, dark))
    y1, y2 = light["YBINNING"][0], flat.get("YBINNING", [None])[0]
    out = {
        "light": {k: light[k][0] for k in ["INSTRUME","FILTER","EXPTIME","CCD-TEMP","YBINNING"]},
        "dark": {"same_exposure": dark["EXPTIME"] == light["EXPTIME"],
                 "temperature_difference_C": abs(lt-dt), "tolerance_C": 1, "meets_temperature": abs(lt-dt) <= 1},
        "flat": {"light_bin_y": y1,"master_bin_y": y2,"missing_as_wildcard_accepts": y1 == y2 or y2 is None,
                 "strict_predicate": "unknown" if y2 is None else str(y1 == y2)}
    }
    assert out["dark"]["same_exposure"] and not out["dark"]["meets_temperature"]
    assert out["flat"]["strict_predicate"] == "unknown"
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
