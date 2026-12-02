"""Optional GDAL oracle. Run with a Python interpreter with osgeo installed."""
import csv
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from osgeo import gdal, ogr

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/ne_110m_geographic_lines.shp"
KEYS = ("xmin", "ymin", "xmax", "ymax")


def vertices(geom):
    if geom.GetGeometryCount():
        for i in range(geom.GetGeometryCount()):
            yield from vertices(geom.GetGeometryRef(i))
    else:
        for i in range(geom.GetPointCount()):
            yield geom.GetPoint_2D(i)


def audit(path, fmt, output, status):
    run = subprocess.run([sys.executable, str(ROOT / "shapeledger.py"), str(path), "-f", fmt,
                          "-o", str(output)], capture_output=True, text=True)
    assert run.returncode == status, (run.returncode, run.stderr)


def main():
    ogr.UseExceptions()
    ds = ogr.Open(str(INPUT))
    boxes = []
    vertex_counts = []
    for feature in ds.GetLayer():
        coords = list(vertices(feature.GetGeometryRef()))
        xs, ys = zip(*coords)
        boxes.append([min(xs), min(ys), max(xs), max(ys)])
        vertex_counts.append(len(coords))
    assert len(boxes) == 6
    full = [op(values) for op, values in zip((min, min, max, max), zip(*boxes))]
    with tempfile.TemporaryDirectory() as dirname:
        temp = Path(dirname)
        report, table = temp/"report.json", temp/"slots.csv"
        audit(INPUT, "json", report, 0)
        audit(INPUT, "csv", table, 0)
        obj = json.loads(report.read_text())
        with table.open(newline="") as handle:
            csv_rows = list(csv.DictReader(handle))
        assert [[float(r[k]) for k in KEYS] for r in csv_rows] == boxes
        assert [[r[k] for k in KEYS] for r in obj["records"]] == boxes
        assert [obj["measured_extent"][k] for k in KEYS] == full
        path = temp/"stale.shp"
        for ext in (".shp", ".dbf", ".shx"):
            shutil.copyfile(INPUT.with_suffix(ext), path.with_suffix(ext))
        for ext, pos, value in [(".shp", 112, -222.), (".shp", 52, 200.), (".shx", 52, 200.)]:
            with path.with_suffix(ext).open("r+b") as handle:
                handle.seek(pos)
                handle.write(struct.pack("<d", value))
        stale_ds = ogr.Open(str(path))
        gdal_summary = stale_ds.GetLayer().GetExtent()
        stale_ds = None
        audit(path, "json", report, 1)
        stale = json.loads(report.read_text())
        found = [(d["file"],d["byte"],d["code"]) for d in stale["diagnostics"]]
        assert found == [("shp",112,"extent_xmin"),("shp",52,"extent_xmax"),("shx",52,"extent_xmax")]
        assert stale["measured_extent"] == obj["measured_extent"]
    print(json.dumps({"gdal": gdal.VersionInfo("RELEASE_NAME"), "verified_slots": len(boxes),
                      "vertex_counts": vertex_counts, "json_and_csv_exact_components": 4*len(boxes),
                      "coordinate_extent": obj["measured_extent"], "stale_ogr_summary_xmax": gdal_summary[1],
                      "stale_shapeledger_diagnostics": stale["diagnostics"]}, indent=2))


if __name__ == "__main__":
    main()
