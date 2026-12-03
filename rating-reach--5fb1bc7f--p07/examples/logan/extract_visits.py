"""Extract exact-time paired discharge and mean gage height from the saved USGS response."""
import csv
import json
import sys
from pathlib import Path

src = Path(__file__).with_name("field-measurements.geojson")
groups = {}
types = {"MeanGageHeight": ("00065", "ft"), "Discharge": ("00060", "ft^3/s")}
for feature in json.loads(src.read_bytes())["features"]:
    p = feature["properties"]
    kind = p["reading_type"]
    if kind not in types:
        continue
    if (p["parameter_code"], p["unit_of_measure"]) != types[kind]:
        raise ValueError("unexpected quantity or unit")
    key = (p["time"], p["monitoring_location_id"], p["field_visit_id"])
    group = groups.setdefault(key, {})
    if kind in group:
        raise ValueError("ambiguous visit/time pair")
    group[kind] = (p["value"], feature["id"])
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["id","station","time","basis","stage_ft","measured_cfs","source"])
for (time, site, visit_id), group in sorted(groups.items()):
    if group.keys() != types.keys():
        raise ValueError(f"incomplete pair {visit_id}")
    h, h_id = group["MeanGageHeight"]
    q, q_id = group["Discharge"]
    writer.writerow([visit_id,site.removeprefix("USGS-"),time,"gage_height",h,q,
                     f"USGS field-measurements {h_id} / {q_id}"])
