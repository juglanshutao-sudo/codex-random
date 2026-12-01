"""Run from the ClockTrail project root. For the original revision add --legacy."""
import csv
import json
import math
import statistics
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def geo(path):
    return json.loads(path.read_bytes())["features"]


def earth_angle(a, b):
    def unit(lonlat):
        lon, lat = map(math.radians, lonlat)
        return (math.cos(lat)*math.cos(lon), math.cos(lat)*math.sin(lon), math.sin(lat))
    chord = math.dist(unit(a), unit(b))
    return 2 * math.asin(chord/2) * 6371008.8


def cli(photos, anchors, track, out, *extra):
    subprocess.run([sys.executable, "-B", "clocktrail.py", "--photos", photos, "--anchors", anchors,
                    "--gpx", track, "--out", out, *extra], check=True)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    photos, anchors, gpx = [root / n for n in ["photos.csv", "anchors.csv", "one.gpx"]]
    photos.write_text("camera,session,file,local,observer,status\na,f,p.jpg,2026-12-01T00:00:05,boat-01,deck\n")
    anchors.write_text("camera,session,local,zone,utc,bound_s,meter\n"
                       "a,f,2026-12-01T00:00:00,Z,2026-12-01T00:00:00Z,0,A\n"
                       "a,f,2026-12-01T00:00:10,Z,2026-12-01T00:00:10.000001Z,0,B\n")
    gpx.write_text('<gpx><trk><trkseg><trkpt lat="35" lon="-80"><time>2026-12-01T00:00:05Z</time>'
                   '</trkpt></trkseg></trk></gpx>')
    cli(photos, anchors, gpx, root/"edge")
    edge = rows(root/"edge/review.csv")[0]
    print("fractional", edge["status"], edge.get("utc_remainder_us"), edge.get("observer"))
    if "--legacy" in sys.argv:
        assert edge["status"] == "located" and "observer" not in edge
        sys.exit()
    assert edge["status"] == "no_track_support" and edge["utc_remainder_us"] == "1/2"
    assert edge["observer"] == "boat-01" and edge["photo.status"] == "deck"
    assert not geo(root/"edge/positions.geojson")
    anchors.write_text(anchors.read_text().replace("10.000001Z", "10Z"))
    cli(photos, anchors, gpx, root/"exact")
    feature, = geo(root/"exact/positions.geojson")
    assert feature["properties"]["observer"] == "boat-01" and feature["properties"]["photo.status"] == "deck"
    quality = json.loads((root/"exact/quality.json").read_text())
    assert [a["metadata"]["meter"] for a in quality["clocks"][0]["anchors"]] == ["A","B"]
    a = Path("samples/ashland")
    for label, checks, count in [("pass", "checks.csv", 8), ("flag", "checks-contradiction.csv",4)]:
        cli(a/"photos.csv", a/"anchors.csv", a/"support.gpx", root/label,"--clock-checks", a/checks)
        assert len(geo(root/label/"positions.geojson")) == count
    held = {r["utc"]: [float(r["lon"]), float(r["lat"])] for r in rows(a/"held_positions.csv")}
    fixes = {p.findtext("{*}time"):[float(p.get("lon")),float(p.get("lat"))]
             for p in ET.parse(a/"support.gpx").findall(".//{*}trkpt")}
    assert len(fixes) == 9 and len(held) == 8 and held.keys().isdisjoint(fixes)
    errors, carry = [], []
    for f in geo(root/"pass/positions.geojson"):
        props = f["properties"]
        truth = held[props["corrected_utc"]]
        errors.append(earth_angle(f["geometry"]["coordinates"], truth))
        carry.append(earth_angle(fixes[props["left_utc"]], truth))
    scores = statistics.median(errors), max(errors), statistics.median(carry)
    print("held-out median, max, previous-fix median (m):", *[round(v,3) for v in scores])
    assert all(abs(x-y)<0.002 for x,y in zip(scores,(5.764,16.962,19.852)))
