import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from seam_atlas import convert


class ArcBounds(unittest.TestCase):
    def test_cover_segments_not_only_vertices(self):
        line = {"type": "LineString", "coordinates": [[-170, 1], [0, 0], [170, 2]]}
        self.assertEqual(convert(line, bounds=True)[0]["bbox"], [-170, 0, 170, 2])
        line["coordinates"] = [[170,2,4],[-170,-1,8]]
        self.assertEqual(convert(line, bounds=True)[0]["bbox"], [170,-1,4,-170,2,8])

    def test_full_circle_and_empty(self):
        line = {"type":"LineString","coordinates":[[-180,2],[-90,0],[0,3],[90,1],[180,2]]}
        self.assertEqual(convert(line, bounds=True)[0]["bbox"],[-180,0,180,3])
        self.assertNotIn("bbox",convert({"type":"FeatureCollection","features":[]},bounds=True)[0])

    def test_collection_rejects_reserved_wrong_shape_and_preserves_foreign_metadata(self):
        geometry = {"type": "GeometryCollection", "geometries": [
            {"type": "LineString", "coordinates": [[171, 3], [-171, 5]]}
        ], "survey": {"features": ["ordinary user data"]}}
        self.assertEqual(convert(geometry, bounds=True)[0]["bbox"], [171, 3, -171, 5])
        self.assertEqual(convert(geometry, bounds=True)[0]["survey"], geometry["survey"])
        with self.assertRaisesRegex(ValueError, "features"):
            convert({**geometry, "features": ["wrong container"]}, bounds=True)

    def test_bom_pipe(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"cut"
            data=b'\xef\xbb\xbf'+json.dumps({"type":"LineString","coordinates":[[170,10],[-175,13]]}).encode()
            proc=subprocess.run([sys.executable,"seam_atlas.py","-",str(target),"--bbox"],input=data,capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads((target/"geometry.geojson").read_text())["bbox"],[170,10,-175,13])
