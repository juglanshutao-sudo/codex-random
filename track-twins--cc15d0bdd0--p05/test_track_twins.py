import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NS = {"g": "http://www.topografix.com/GPX/1/1"}
KML = "http://www.opengis.net/kml/2.2"
GX = "http://www.google.com/kml/ext/2.2"


class TrackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def run_cli(self, source, code, name="result"):
        target = self.work / name
        proc = subprocess.run([sys.executable, str(ROOT / "track_twins.py"), str(source), str(target)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        return target

    def make_kml(self, content):
        path = self.work / "test.kml"
        path.write_text(f'<kml xmlns="{KML}" xmlns:t="{GX}"><Placemark>{content}</Placemark></kml>')
        return path

    def test_gaps_and_ambiguous_track_are_isolated(self):
        target = self.run_cli(ROOT / "fixtures/rest-stop.kml", 2)
        root = ET.parse(target / "track.gpx")
        segs = root.findall(".//g:trkseg", NS)
        self.assertEqual([len(s) for s in segs], [1, 1, 2])
        self.assertEqual(segs[1][0].attrib["lon"], "120.3")
        self.assertEqual(segs[1][0].findtext("g:time", namespaces=NS), "2024-02-29T15:59:59Z")
        self.assertEqual(segs[0][0].findtext("g:time", namespaces=NS), "2024-02-29T15:59:57.123456789Z")
        report = json.loads((target / "audit.json").read_text())
        self.assertEqual(report["tracks"][0]["rows"][1]["issues"], ["coord-empty"])
        self.assertEqual(report["tracks"][0]["rows"][2]["output"], [1, 2, 1])
        self.assertEqual(report["tracks"][2]["issues"], ["counts-differ"])
        self.assertTrue(all(r["output"] is None for r in report["tracks"][2]["rows"]))

    def test_real_data_point_by_point(self):
        source = ROOT / "fixtures/edge705-excerpt.kml"
        target = self.run_cli(source, 0)
        source_root = ET.parse(source)
        points = ET.parse(target / "track.gpx").findall(".//g:trkpt", NS)
        times = source_root.findall(f".//{{{KML}}}when")
        coords = source_root.findall(f".//{{{GX}}}coord")
        self.assertEqual(len(points), 7)
        for point, when, coord in zip(points, times, coords, strict=True):
            lon, lat, _ = coord.text.split()
            self.assertEqual((point.get("lon"), point.get("lat")), (lon, lat))
            self.assertEqual(point.findtext("g:time", namespaces=NS), when.text)
            self.assertIsNone(point.find("g:ele", NS))

    def test_invalid_rows_are_explained(self):
        bad = [("2024-02-30T00:00:00Z", "0 0", "when-invalid"),
               ("2024-02-29", "1 1", "when-invalid"),
               ("2024-02-29T00:00:00", "0 0", "when-invalid"),
               ("2024-02-29T00:00:00+16:00", "0 0", "when-invalid"),
               ("2024-02-29T00:00:00Z", "NaN 1", "coord-number"),
               ("2024-02-29T00:00:00Z", "1 91", "coord-range"),
               ("2024-02-29T00:00:00Z", "1,2,3", "coord-arity")]
        content = "".join(f"<when>{w}</when><t:coord>{c}</t:coord>" for w,c,_ in bad)
        target = self.run_cli(self.make_kml("<t:Track>"+content+"</t:Track>"), 2)
        self.assertFalse((target / "track.gpx").exists())
        rows = json.loads((target / "audit.json").read_text())["tracks"][0]["rows"]
        self.assertEqual([r["issues"] for r in rows], [[issue] for _, _, issue in bad])

    def test_xsd_midnight_and_zero_offset_preserve_slots(self):
        cases = [
            ("2024-12-31T24:00:00Z", "2025-01-01T00:00:00Z"),
            ("2025-01-01T00:00:00-00:00", "2025-01-01T00:00:00Z"),
            ("2025-01-01T00:01:00Z", "2025-01-01T00:01:00Z"),
            ("2024-02-29T24:00:00.000+14:00", "2024-02-29T10:00:00.000Z"),
            ("9999-12-31T24:00:00+14:00", "9999-12-31T10:00:00Z"),
            ("0001-01-01T00:00:00-00:00", "0001-01-01T00:00:00Z"),
            ("2024-12-31T24:00:01Z", None),
            ("2024-12-31T24:00:00.0001Z", None),
            ("9999-12-31T24:00:00Z", None),
            ("0001-01-01T00:00:00+00:01", None),
        ]
        data = "".join(f"<when>{raw}</when><t:coord>{i} 1</t:coord>" for i,(raw,_) in enumerate(cases))
        dest = self.run_cli(self.make_kml("<t:Track>" + data + "</t:Track>"), 2)
        rows = json.loads((dest / "audit.json").read_text())["tracks"][0]["rows"]
        points = ET.parse(dest / "track.gpx").findall(".//g:trkpt", NS)
        self.assertEqual(len(points), 6)
        for i, (row, (raw, expected)) in enumerate(zip(rows, cases, strict=True)):
            self.assertEqual(row["when"]["raw"], raw)
            if expected is None:
                self.assertIsNone(row["output"])
                self.assertEqual(row["issues"], ["when-invalid"])
            else:
                self.assertEqual(row["output"], [1, 1, i+1])
                self.assertEqual(points[i].get("lon"), str(i))
                self.assertEqual(points[i].findtext("g:time", namespaces=NS), expected)

    def test_decimal_boundary_and_antimeridian(self):
        when = "<when>2024-01-01T00:00:00Z</when>"
        values = ["180 90", "180.00000000000000000000000000001 0", "1e999999999999999999999 1"]
        data = "<t:Track>" + "".join(when + f"<t:coord>{v}</t:coord>" for v in values) + "</t:Track>"
        target = self.run_cli(self.make_kml(data), 2)
        root = ET.parse(target / "track.gpx")
        points = root.findall(".//g:trkpt", NS)
        self.assertEqual([p.attrib for p in points], [{"lat":"90", "lon":"-180"}])
        rows = json.loads((target / "audit.json").read_text())["tracks"][0]["rows"]
        self.assertEqual([r["issues"] for r in rows], [[], ["coord-range"], ["coord-number"]])

    def test_feature_and_namespace_boundaries(self):
        time = "<when>2024-01-01T00:00:00Z</when>"
        base = f"<t:Track>{time}<t:coord>1 2 3</t:coord></t:Track>"
        data = ("<TimeStamp>" + time + "</TimeStamp><ExtendedData><Placemark>" + base +
                "</Placemark></ExtendedData><MultiGeometry>" + base + base + "</MultiGeometry>")
        target = self.run_cli(self.make_kml(data), 0)
        summary = json.loads((target / "audit.json").read_text())["summary"]
        self.assertEqual((summary["output_tracks"], summary["segments"], summary["points"]), (2, 2, 2))

    def test_all_empty_and_unsupported(self):
        empty = self.run_cli(self.make_kml("<t:MultiTrack/><t:Track/>"), 2)
        report = json.loads((empty / "audit.json").read_text())
        self.assertEqual(report["summary"]["issues"], {"empty-multitrack": 1, "empty-track": 1})
        unsupported = self.run_cli(self.make_kml("<LineString/>"), 2, "second")
        self.assertEqual(json.loads((unsupported / "audit.json").read_text())["summary"]["issues"],
                         {"no-gx-tracks": 1})

    def test_bad_xml_and_existing_output(self):
        source = self.work / "broken.kml"
        source.write_text("<kml>")
        target = self.run_cli(source, 1)
        self.assertFalse(target.exists())
        target.mkdir()
        (target / "keep").write_text("untouched")
        self.run_cli(ROOT / "fixtures/edge705-excerpt.kml", 1)
        self.assertEqual([p.name for p in target.iterdir()], ["keep"])


if __name__ == "__main__":
    unittest.main()
