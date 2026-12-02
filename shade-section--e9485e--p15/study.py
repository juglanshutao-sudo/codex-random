"""Re-run the preselected design variants with the public CLI and print one CSV."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
base = json.loads((ROOT / "examples/flagstaff.json").read_text())
variants = {
    "base": {}, "no_eave": {"depth_m": 0}, "shallow": {"depth_m": .45},
    "wide": {"overhang_width_m": 4}, "east": {"facade_azimuth_deg": 90},
    "base_5min": {"step_minutes": 5}, "base_1min": {"step_minutes": 1}}
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["variant", "date", "front_facing_h", "any_direct_h", "equivalent_full_sun_h", "sunlit_m2_at_1000"])
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for name, changes in variants.items():
        config = work / f"{name}.json"
        config.write_text(json.dumps(dict(base, **changes)))
        out = work / name
        subprocess.run([sys.executable, "-B", ROOT / "shade.py", config, "--out", out], check=True, stdout=subprocess.DEVNULL)
        for day in json.loads((out / "summary.json").read_text())["days"]:
            writer.writerow([name, day["date"], day["front_facing_h"], day["any_direct_h"],
                             day["equivalent_full_sun_h"], day["snapshot"]["sunlit_m2"]])
