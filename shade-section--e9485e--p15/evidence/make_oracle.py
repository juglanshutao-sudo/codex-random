"""Regenerate the independent NREL SPA coordinates from the pinned pvlib module."""
import csv
from datetime import datetime
import hashlib
import importlib.util
from pathlib import Path
import sys

import numpy as np

source = Path(sys.argv[1])
if hashlib.sha256(source.read_bytes()).hexdigest() != "ad7762ccca5fd9611ef9e2a9b1e37f95fe4c5b31628616b2ad3e84ea1e5f9202":
    raise ValueError("supply unmodified pvlib v0.13.1 pvlib/spa.py")
spec = importlib.util.spec_from_file_location("oracle_spa", source)
spa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(spa)
rows = [("Golden", 39.742476, -105.1786, 1830.14, "2003-10-17T12:30:30-07:00", 67)]
for day in ["2026-06-21", "2026-12-21"]:
    for t in ["04:30", "07:00", "10:00", "13:00", "16:30", "20:00"]:
        rows.append(("Flagstaff", 35.1983, -111.6513, 2106, f"{day}T{t}:00-07:00", 69))
rows.append(("Cape Town", -33.925, 18.424, 20, "2026-03-20T17:30:00+02:00", 69))
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["site", "latitude", "longitude", "elevation_m", "local_time", "delta_t_s", "geometric_alt_deg", "azimuth_deg"])
for site, lat, lon, elev, local, dt in rows:
    ut = np.array([datetime.fromisoformat(local).timestamp()])
    angles = spa.solar_position(ut, lat, lon, elev, 0, 15, dt, 0)
    writer.writerow([site, lat, lon, elev, local, dt, f"{angles[3,0]:.9f}", f"{angles[4,0]:.9f}"])
