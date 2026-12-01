import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from osgeo import ogr

from rings import audit, read_osm

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


class Topology(unittest.TestCase):
    def setUp(self):
        self.nodes, self.ways, self.relations = read_osm(EXAMPLES / "fieldwork.osm")

    def run_relation(self, rid, ways=None, relation=None):
        return audit(rid, relation or self.relations[rid], self.nodes,
                     self.ways if ways is None else ways)

    def test_island_in_hole(self):
        area, report = self.run_relation(91)
        shape = ogr.CreateGeometryFromJson(json.dumps(area["geometry"]))
        self.assertTrue(shape.IsValid())
        self.assertEqual(shape.Area(), 100 - 64 + 16 - 4)
        self.assertEqual(report["rings"][1], {"outer":[19], "inner":[[22]]})

    def test_reversing_members_preserves_geometry(self):
        tags, members = self.relations[91]
        before, _ = self.run_relation(91)
        after, _ = self.run_relation(91, {k:v[::-1] for k,v in self.ways.items()},
                                     (tags, members[::-1]))
        self.assertEqual(before, after)

    def test_role_and_alias_clues(self):
        _, role = self.run_relation(92)
        _, alias = self.run_relation(93)
        self.assertEqual(role["issues"][0]["other_role_way_ids"], [13])
        self.assertEqual(alias["issues"][0]["coincident_node_ids"], [21])
        self.assertNotIn("other_role_way_ids", alias["issues"][0])

    def test_inner_crossing_shell(self):
        self.nodes[7] = (12,9)
        area, report = self.run_relation(91)
        self.assertIsNone(area)
        self.assertIn("uncontained_inner", {i["code"] for i in report["issues"]})

    def test_invalid_ring(self):
        area, report = self.run_relation(91, {**self.ways, 17:[5,7,6,8,5]})
        self.assertIsNone(area)
        self.assertIn("invalid_ring", {i["code"] for i in report["issues"]})

    def test_incomplete_input(self):
        self.ways[17] = [5, 6, 345, 5]
        del self.ways[19]
        area, report = self.run_relation(91)
        self.assertIsNone(area)
        self.assertIn({"code":"missing_way", "role":"outer", "way_ids":[19]}, report["issues"])
        self.assertIn({"code":"missing_nodes", "role":"inner", "way_ids":[17], "node_ids":[345]},
                      report["issues"])

    def test_contact_must_share_id(self):
        # A hole touches the interior of a shell edge; GEOS accepts the surface.
        self.nodes[7] = (10, 8)
        _, report = self.run_relation(91)
        defects = [i for i in report["issues"] if i["code"] == "contact_without_shared_node"]
        self.assertEqual(defects, [{"code":"contact_without_shared_node", "point":(10.,8.),
                                    "way_ids":[10,13,17]}])

    def test_shared_point_is_accepted(self):
        self.nodes[7] = (10, 8)
        self.ways[10] = [1,2,7,3]
        area, report = self.run_relation(91)
        self.assertIsNotNone(area, report)

    def test_adjacent_holes_leave_island(self):
        nodes, ways, relations = read_osm(EXAMPLES/"adjacent-holes.osm")
        area, report = audit(785900, relations[785900], nodes, ways)
        self.assertEqual(report["status"], "exported")
        shape = ogr.CreateGeometryFromJson(json.dumps(area["geometry"]))
        self.assertTrue(shape.IsValid())
        self.assertEqual(shape.GetGeometryCount(), 2)
        self.assertAlmostEqual(shape.Area(), 0.05**2 - 0.03**2 + 0.01**2)

    def test_antimeridian(self):
        self.nodes[1] = (-176.,1.)
        area, report = self.run_relation(91)
        self.assertIsNone(area)
        self.assertIn("unsupported_antimeridian", {i["code"] for i in report["issues"]})


class Command(unittest.TestCase):
    def test_exit_and_preservation(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "bundle"
            def call(source, *args):
                return subprocess.run([sys.executable, str(ROOT/"rings.py"), str(source), str(out), *args],
                                      text=True, capture_output=True)
            self.assertEqual(call(EXAMPLES/"fieldwork.osm", "--relation", "404").returncode, 2)
            self.assertFalse(out.exists())
            bad = Path(directory)/"malformed.osm"
            bad.write_text("<osm")
            self.assertEqual(call(bad).returncode, 2)
            self.assertFalse(out.exists())
            self.assertEqual(call(EXAMPLES/"fieldwork.osm").returncode, 1)
            first = {f.name:f.read_bytes() for f in out.iterdir()}
            self.assertEqual(call(EXAMPLES/"monaco.osm").returncode, 2)
            self.assertEqual(first, {f.name:f.read_bytes() for f in out.iterdir()})

    def test_live_snapshot(self):
        nodes, ways, relations = read_osm(EXAMPLES/"monaco.osm")
        rid = 1124039
        area, report = audit(rid, relations[rid], nodes, ways)
        self.assertEqual(area["id"], f"relation/{rid}")
        self.assertEqual(len(report["auxiliary_members"]), 3)
        self.assertEqual(len(report["rings"][0]["outer"]), 14)
        self.assertEqual(len(nodes), 519)
