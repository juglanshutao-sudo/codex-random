"""Optional GIS cross-check: /usr/bin/python3 tests/check_reference.py DIR INPUT."""
import csv
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from osgeo import ogr
import pyproj

ogr.UseExceptions()

out, src = map(Path, sys.argv[1:])
sphere = pyproj.Geod(a=6371008.8, f=0)
ellipsoid = pyproj.Geod(ellps="WGS84")
source = ET.parse(src)
segments = {}
spherical = ellipsoidal = 0.0
for ti, track in enumerate(source.findall("{*}trk"), 1):
    for si, seg in enumerate(track.findall("{*}trkseg"),1):
        pts = [(float(p.get("lon")),float(p.get("lat"))) for p in seg.findall("{*}trkpt")]
        segments[ti,si] = pts
        for a,b in zip(pts,pts[1:]):
            spherical += sphere.inv(*a,*b)[2]
            ellipsoidal += ellipsoid.inv(*a,*b)[2]

with (out/"stations.csv").open() as stream:
    rows = list(csv.DictReader(stream))
maximum = 0.
for row in rows:
    pts = segments[int(row["track"]), int(row["segment"])]
    a, b = (pts[int(row[k])-1] for k in ("source_from","source_to"))
    az, _, length = sphere.inv(*a,*b)
    x, y, _ = sphere.fwd(*a, az, length * float(row["fraction"]))
    error = sphere.inv(x,y,float(row["lon"]),float(row["lat"]))[2]
    maximum = max(maximum,error)
    assert error < .0002, (row,error)
endpoints = [r for r in rows if r["boundary"] in ("both","end")]
if endpoints:
    delta = abs(sum(float(r["segment_m"]) for r in endpoints) - spherical)
    assert delta < 1e-6*len(segments),delta
data = ogr.Open(str(out/"stations.gpx"))
assert data
waypoints = data.GetLayerByName("waypoints").GetFeatureCount()
track_points = data.GetLayerByName("track_points").GetFeatureCount()
assert waypoints == len(rows) + len(source.findall("{*}wpt"))
assert track_points == sum(map(len,segments.values()))
print(f"pyproj {pyproj.__version__}, PROJ {pyproj.proj_version_str}: {src.name}")
print(f"sphere={spherical:.6f} m; WGS84 ellipsoid={ellipsoidal:.6f} m; difference={spherical-ellipsoidal:.6f} m")
print(f"station reference maximum separation={maximum:.9f} m")
print(f"GDAL GPX driver read {waypoints} waypoints, {track_points} track points")
