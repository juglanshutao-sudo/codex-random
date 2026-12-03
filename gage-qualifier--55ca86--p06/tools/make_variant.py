"""Rebuild the explicitly synthetic AFTER snapshot. Never an official revision."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
doc = json.loads((root / "data/fall-window.geojson").read_text())
rows = doc["features"]
# Use deliberately distinct local folds; mutations use the raw 1-based row list.
rows[4]["properties"]["value"] = "2.84"
rows[5]["properties"]["value"] = "2.830"
rows[6]["properties"].update(approval_status="Provisional", qualifier=["ESTIMATED", "ICE"])
rows[8]["properties"]["last_modified"] = "2026-11-30T09:12:01Z"
rows[9]["properties"]["time"] = "2024-11-03T01:15:00-05:00"
rows[10]["properties"]["unit_of_measure"] = "test-unit"
rows[10]["properties"]["method_category"] = "TEST"
del rows[12:14]
from copy import deepcopy
extra = deepcopy(rows[0])
extra["properties"].update(time="2024-11-03T07:05:00Z", value="2.81")
extra["id"] = "synthetic-off-grid-reading"
rows.append(extra)
doc = dict(type="FeatureCollection", synthetic=True, description="TEST ONLY: constructed counterfactual snapshot",
           synthetic_parent_query=next(link["href"] for link in doc["links"] if link["rel"] == "self"),
           features=list(reversed(rows)), numberReturned=len(rows))
(root / "data/SYNTHETIC-after.geojson").write_text(json.dumps(doc, indent=2) + "\n")
