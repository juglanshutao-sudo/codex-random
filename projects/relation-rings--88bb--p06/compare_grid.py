"""Compare exported surfaces with upstream default WKT for relation cases."""
import argparse
import csv
import json
from pathlib import Path

from osgeo import ogr

from rings import audit, read_osm


def compare(root):
    for folder in sorted((root / "grid/data/7").glob("[0-9][0-9][0-9]")):
        meta = json.loads((folder / "test.json").read_text())
        nodes, ways, relations = read_osm(folder / "data.osm")
        for target in meta["areas"]["default"]:
            if target["from_type"] != "relation":
                continue
            rid = target["from_id"]
            area, report = audit(rid, relations[rid], nodes, ways)
            expected = target["wkt"] != "INVALID"
            matched = expected == bool(area)
            if expected and area:
                reference = ogr.CreateGeometryFromWkt(target["wkt"])
                actual = ogr.CreateGeometryFromJson(json.dumps(area["geometry"]))
                matched = bool(reference.SymDifference(actual).IsEmpty())
            codes = sorted({e["code"] for e in report["issues"]})
            yield (meta["test_id"], rid, "geometry" if expected else "invalid",
                   report["status"], "match" if matched else "difference", " ".join(codes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="pinned osmcode/osm-testdata checkout")
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    rows = list(compare(args.upstream))
    with args.csv.open("w", newline="", encoding="utf-8") as sink:
        writer = csv.writer(sink)
        writer.writerow(("case", "relation", "upstream", "observed", "comparison", "diagnostics"))
        writer.writerows(rows)
    print(f"{sum(row[4]=='match' for row in rows)}/{len(rows)} relation surfaces match the upstream default")
