"""Offline regression checks. Run from any working directory with Python 3.10+."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"


class SpliceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def run_edit(self, manifest, expected=0, name="result"):
        manifest_path = self.folder / "edit.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf8")
        out = self.folder / name
        cmd = [sys.executable, "-B", str(ROOT / "splice.py"), str(manifest_path), str(out)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.stderr = proc.stderr
        self.assertEqual(proc.returncode, expected, proc.stderr)
        return out

    def fixture(self, filename="harbour"):
        m = json.loads((EX / (filename + ".json")).read_text())
        for seg in m["segments"]:
            seg["source"] = str(EX / seg["source"])
        return m

    def test_clip_parent_and_closure(self):
        out = self.run_edit(self.fixture())
        m = json.loads((out / "mapping.json").read_text())
        doc = ET.parse(out / "merged.eaf")
        times = {s.get("TIME_SLOT_ID"): int(s.get("TIME_VALUE")) for s in doc.findall(".//TIME_SLOT")}
        self.assertEqual(list(times.values()), sorted(times.values()))
        self.assertEqual(len(times), len(doc.findall(".//ALIGNABLE_ANNOTATION")) * 2)
        records = {(a["segment"], a["source_id"]): a for a in m["annotations"]}
        speech = records["jetty-line", "a3"]
        self.assertEqual(speech["source_ms"], [800,2500])
        self.assertEqual(speech["output_ms"], [0,1200])
        self.assertNotEqual(speech["output_id"], records["slipway-answer", "a3"]["output_id"])
        self.assertEqual(records["jetty-line", "a7"]["output_ms"], [0,300])
        self.assertEqual(records["jetty-line", "a8"]["output_parent"], records["jetty-line", "a7"]["output_id"])
        flat = {e.get("ANNOTATION_ID"): e for e in doc.findall("./TIER/ANNOTATION/*")}
        self.assertEqual(len(flat), 16)
        for a in records.values():
            node = flat[a["output_id"]]
            if node.tag == "ALIGNABLE_ANNOTATION":
                self.assertEqual([times[node.get(k)] for k in ("TIME_SLOT_REF1", "TIME_SLOT_REF2")], a["output_ms"])
            else:
                self.assertEqual(node.get("ANNOTATION_REF"), a["output_parent"])
                self.assertIn(a["output_parent"], flat)

    def test_select_grandchild_and_change_selectors(self):
        m = self.fixture()
        m["segments"][0]["tiers"] = ["gloss"]
        m["segments"][1]["tiers"] = ["translation"]
        out = self.run_edit(m)
        mapping = json.loads((out / "mapping.json").read_text())
        a, b = mapping["segments"]
        self.assertEqual(a["included_tiers"], ["speech", "word", "gloss"])
        self.assertEqual(b["included_tiers"], ["speech", "translation"])
        self.assertEqual(set(a["excluded_tiers"]), {"translation", "ambience"})
        by_id = {a["output_id"]: a for a in mapping["annotations"]}
        for child in by_id.values():
            if child["tier"] == "gloss":
                word = by_id[child["output_parent"]]
                self.assertEqual(word["tier"], "word")
                self.assertEqual(by_id[word["output_parent"]]["tier"], "speech")
        doc = ET.parse(out / "merged.eaf")
        self.assertEqual({v.get("TIER_ID") for v in doc.findall("TIER")}, {"speech", "word", "gloss", "translation"})
        self.assertTrue(doc.findall("./TIER[@TIER_ID='gloss']/ANNOTATION/REF_ANNOTATION"))

    def test_invalid_tier_selectors(self):
        for i, (selection, code) in enumerate([([], "tier-selector"), ("word","tier-selector"),
                                              (["word","word"],"tier-selector"), (["absent"],"unknown-tier")]):
            m = self.fixture()
            m["segments"][0]["tiers"] = selection
            out = self.run_edit(m, 2, str(i))
            self.assertEqual(json.loads((out / "conflicts.json").read_text())["code"], code)

    def test_empty_and_source_notes(self):
        m = self.fixture()
        doc = ET.parse(m["segments"][0]["source"])
        header = doc.find("HEADER")
        for value in ["Original notation conventions", "  备注 & accents  "]:
            ET.SubElement(header, "PROPERTY", NAME="session-note").text = value
        src = self.folder / "noted.eaf"
        doc.write(src, encoding="utf-8")
        m["segments"][0]["source"] = str(src)
        m["segments"][1].update({"in": 80000, "out": 85000})
        out = self.run_edit(m)
        segments = json.loads((out / "mapping.json").read_text())["segments"]
        self.assertEqual([x["annotation_count"] for x in segments], [7, 0])
        self.assertEqual(segments[1]["warnings"], ["empty-clip"])
        self.assertIn("empty-clip slipway-answer [80000, 85000) produced 0 annotations", self.stderr)
        notes = segments[0]["source_header"]["properties"]
        self.assertEqual([p["value"] for p in notes], ["Original notation conventions", "  备注 & accents  "])

    def test_source_reused_and_touch(self):
        m = self.fixture()
        m["segments"] = [m["segments"][0], dict(m["segments"][0], id="encore", at=1200)]
        out = self.run_edit(m)
        rec = json.loads((out / "mapping.json").read_text())["annotations"]
        self.assertEqual([r["output_ms"] for r in rec if r["source_id"] == "a3"], [[0,1200],[1200,2400]])

    def test_unresolved_overlap(self):
        out = self.run_edit(self.fixture("overlap"), 2)
        c = json.loads((out / "conflicts.json").read_text())
        self.assertEqual(c["code"], "target-overlap")
        self.assertIn({"tier":"speech","left":["jetty-line","a3"],"right":["slipway-answer","a3"],"overlap_ms":[700,1200]}, c["collisions"])
        self.assertEqual([p.name for p in out.iterdir()], ["conflicts.json"])

    def test_corrupt_references_and_definition_conflict(self):
        for i, (target, key, value, expected) in enumerate([
            (".//REF_ANNOTATION", "ANNOTATION_REF", "missing", "association"),
            ("./TIER", "PARTICIPANT", "Another speaker", "definition-conflict"),
            (".//ALIGNABLE_ANNOTATION", "TIME_SLOT_REF1", "missing", "time-slot"),
            (".//TIER[@TIER_ID='word']/ANNOTATION/ALIGNABLE_ANNOTATION", "TIME_SLOT_REF2", "ts6", "containment"),
        ]):
            with self.subTest(expected=expected):
                d = ET.parse(EX / "slipway.eaf")
                d.find(target).set(key, value)
                bad = self.folder / "changed.eaf"
                d.write(bad, encoding="utf-8")
                m = self.fixture()
                m["segments"][1]["source"] = str(bad)
                out = self.run_edit(m, 2, str(i))
                self.assertEqual(json.loads((out / "conflicts.json").read_text())["code"], expected)

    def test_existing_directory_is_preserved(self):
        m = self.fixture()
        out = self.run_edit(m)
        original = (out / "mapping.json").read_bytes()
        self.run_edit(self.fixture("overlap"), 2)
        self.assertEqual((out / "mapping.json").read_bytes(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
