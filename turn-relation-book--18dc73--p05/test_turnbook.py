import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

import turnbook

ROOT = Path(__file__).resolve().parent
THREE = ROOT / "examples/three-arms.osm"


class Audit(unittest.TestCase):
    def setUp(self):
        self.xml = ET.parse(THREE).getroot()

    def read(self):
        return turnbook.inspect(io.BytesIO(ET.tostring(self.xml)), 1)

    def rule(self, rid, orig, dest, value):
        rel = ET.SubElement(self.xml, "relation", id=str(rid))
        for role, kind, ref in (("from", "way", orig), ("via", "node", 1), ("to", "way", dest)):
            ET.SubElement(rel, "member", role=role, type=kind, ref=str(ref))
        for key, val in (("type", "restriction"), ("restriction", value)):
            ET.SubElement(rel, "tag", k=key, v=val)
        return rel

    def test_hand_scored_matrix(self):
        report = self.read()
        self.assertEqual([r["status"] for r in report["rows"]], [
            "prohibited", "required", "prohibited",
            "unopposed", "unopposed", "unopposed",
            "unopposed", "unopposed", "prohibited"])
        self.assertEqual(report["rows"][1]["requires"], [100])
        self.assertEqual(report["rows"][8]["excludes"], [101])
        self.assertEqual(report["diagnostics"][0], dict(object="relation", id=102, code="missing_ways", detail="99"))

    def test_competing_mandatory_targets(self):
        self.rule(104, 10, 30, "only_straight_on")
        rows = self.read()["rows"]
        self.assertEqual(rows[1]["requires"], [100])
        self.assertEqual(rows[1]["excludes"], [104])
        self.assertEqual([r["status"] for r in rows[:3]], ["prohibited", "conflict", "conflict"])

    def test_direct_no_only_conflict(self):
        self.rule(105, 10, 20, "no_left_turn")
        row = self.read()["rows"][1]
        self.assertEqual((row["status"], row["requires"], row["excludes"]), ("conflict", [100], [105]))

    def test_motorcar_conditional_namespace(self):
        base = self.read()
        t = ET.SubElement(self.xml.find("way[@id='10']"), "tag", v="yes @ (Mo-Fr 07:00-09:00)")
        for namespace in ("oneway:bicycle", "oneway:bus", "bicycle"):
            with self.subTest(namespace=namespace):
                t.set("k", namespace + ":conditional")
                self.assertEqual(base, self.read())
        for namespace in ("oneway", "oneway:motorcar", "oneway:vehicle", "motor_vehicle:forward", "access"):
            with self.subTest(namespace=namespace):
                t.set("k", namespace + ":conditional")
                report = self.read()
                self.assertEqual(len(report["rows"]), 4)
                self.assertIn("qualified_access", [d["code"] for d in report["diagnostics"]])

    def test_reverse_oneway(self):
        ET.SubElement(self.xml.find("way[@id='10']"), "tag", k="oneway", v="-1")
        report = self.read()
        self.assertNotIn(10, [a["way"] for a in report["incoming"]])
        self.assertIn(10, [a["way"] for a in report["outgoing"]])
        self.assertTrue(any(d["code"] == "unavailable_direction" and d["id"] == 100 for d in report["diagnostics"]))

    def test_unknown_and_implied_directions(self):
        ET.SubElement(self.xml.find("way[@id='20']"), "tag", k="oneway", v="reversible")
        ET.SubElement(self.xml.find("way[@id='30']"), "tag", k="junction", v="roundabout")
        report = self.read()
        self.assertEqual([a["way"] for a in report["outgoing"]], [10, 30])
        self.assertEqual([a["way"] for a in report["incoming"]], [10])

    def test_conditional_only_skipped(self):
        rel = self.xml.find("relation[@id='100']")
        ET.SubElement(rel, "tag", k="restriction:conditional", v="only_right_turn @ (Mo-Fr)")
        report = self.read()
        self.assertEqual(report["applied_relations"], [101])
        self.assertTrue(all(r["status"] == "unopposed" for r in report["rows"][:3]))
        self.assertIn("qualified_restriction", [d["code"] for d in report["diagnostics"]])

    def test_via_way_not_applied(self):
        via = self.xml.find("relation/member[@role='via']")
        via.set("type", "way")
        via.set("ref", "20")
        report = self.read()
        self.assertEqual(report["applied_relations"], [101])
        self.assertEqual(report["diagnostics"][0]["code"], "unsupported_via")

    def test_internal_way_and_endpoint_ambiguity(self):
        way = self.xml.find("way[@id='10']")
        way.append(ET.Element("nd", ref="4"))
        report = self.read()
        pairs = [r for r in report["rows"] if r["from_way"] == r["to_way"] == 10]
        self.assertEqual(sorted(r["reverse_same_edge"] for r in pairs), [False, False, True, True])
        self.assertEqual(report["diagnostics"][0]["code"], "ambiguous_endpoint")

    def test_extract_missing_neighbor(self):
        self.xml.remove(self.xml.find("node[@id='2']"))
        report = self.read()
        self.assertFalse(any(r["from_node"] == 2 or r["to_node"] == 2 for r in report["rows"]))
        self.assertIn("missing_nodes", [d["code"] for d in report["diagnostics"]])

    def test_real_junctions(self):
        uk = turnbook.inspect(ROOT / "examples/york-stoke.osm", 270186)
        self.assertEqual([r["excludes"] for r in uk["rows"] if r["excludes"]], [[113421], [417986]])
        self.assertEqual(len(uk["rows"]), 16)
        ca = turnbook.inspect(ROOT / "examples/pender-granville.osm", 278079897)
        self.assertEqual(ca["applied_relations"], [7003929, 7784241])
        self.assertEqual(sum(r["status"] == "prohibited" for r in ca["rows"]), 2)
        self.assertEqual(len(ca["rows"]), 4)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "turnbook.py"), *map(str, args)], capture_output=True, text=True)

    def test_cli_formats(self):
        table = self.cli(THREE, 1, "--format", "csv")
        self.assertEqual(table.returncode, 0)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(table.stdout)))), 9)
        self.assertIn("relation/102", table.stderr)
        self.assertEqual(json.loads(self.cli(THREE, 1, "--format", "json").stdout)["applied_relations"], [100, 101])
        self.assertIn("3 incoming", self.cli(THREE, 1).stdout)

    def test_exceptions_on_an_ordinary_car(self):
        rel = self.xml.find("relation[@id='100']")
        exception = ET.SubElement(rel, "tag", k="except")
        for value, expect in [("bicycle; psv", "evaluated"), ("motorcar", "motorcar_exempt"),
                              ("bus;vehicle", "motorcar_exempt"), ("custom_mode", "unresolved_exception"),
                              ("", "unresolved_exception"), ("psv;unknown", "unresolved_exception")]:
            with self.subTest(value=value):
                exception.set("v", value)
                audit = turnbook.inspect(io.BytesIO(ET.tostring(self.xml)), 1, 100)
                self.assertEqual(audit["relation_detail"]["outcome"], expect)
                self.assertEqual(len(audit["rows"]), 3 if expect == "evaluated" else 0)
                self.assertEqual(audit["relation_detail"]["tags"]["except"], value)
        exception.set("v", "bicycle")
        ET.SubElement(rel, "tag", k="restriction:conditional", v="no_right_turn @ (Mo-Fr)")
        audit = turnbook.inspect(io.BytesIO(ET.tostring(self.xml)), 1, 100)
        self.assertEqual(audit["relation_detail"]["outcome"], "qualified_restriction")
        self.assertEqual(audit["rows"], [])

    def test_trace_shows_opposing_evidence(self):
        self.rule(105, 10, 20, "no_left_turn")
        audit = turnbook.inspect(io.BytesIO(ET.tostring(self.xml)), 1, 105)
        self.assertEqual(len(audit["rows"]), 1)
        self.assertEqual(audit["rows"][0]["requires"], [100])
        self.assertEqual(audit["rows"][0]["excludes"], [105])
        self.assertEqual(audit["rows"][0]["status"], "conflict")

    def test_private_exit_and_missing_member_trace(self):
        ca = ROOT / "examples/pender-granville.osm"
        detail = turnbook.inspect(ca, 278079897, 6930540)["relation_detail"]
        self.assertEqual(detail["outcome"], "unavailable_direction")
        legs = {leg["role"]: leg for leg in detail["legs"]}
        self.assertEqual(legs["from"]["eligible_neighbors"], [8455831624])
        self.assertEqual(legs["to"]["eligible_neighbors"], [])
        self.assertEqual(legs["to"]["adjacent_nodes"], [8455831626])
        self.assertEqual(legs["to"]["way_diagnostics"][0]["code"], "access_omitted")
        broken = turnbook.inspect(THREE, 1, 102)
        self.assertEqual(broken["relation_detail"]["outcome"], "missing_ways")
        self.assertEqual(broken["rows"], [])

    def test_trace_cli_export(self):
        csv_cmd = self.cli(THREE, 1, "--relation", 100, "--format", "csv")
        rows = list(csv.DictReader(io.StringIO(csv_cmd.stdout)))
        self.assertEqual(csv_cmd.returncode, 0)
        self.assertEqual([r["status"] for r in rows], ["prohibited", "required", "prohibited"])
        self.assertIn("eligible=[2]", csv_cmd.stderr)
        report = json.loads(self.cli(THREE, 1, "--relation", 102, "--format", "json").stdout)
        self.assertEqual(report["relation_detail"]["outcome"], "missing_ways")
        self.assertEqual(self.cli(THREE, 1, "--relation", 999).returncode, 2)
        self.assertEqual(self.cli(THREE, 2, "--relation", 100).returncode, 2)

    def test_cli_missing_junction(self):
        cmd = self.cli(THREE, 999)
        self.assertEqual(cmd.returncode, 2)
        self.assertIn("absent", cmd.stderr)
        self.assertEqual(cmd.stdout, "")


if __name__ == "__main__":
    unittest.main()
