import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stitches import audit, read_rules


def fixture(left="", right="", *, source="en", tuattr="", extra=""):
    return (f'<tmx version="1.4"><header srclang="{source}"/><body><tu {tuattr}>'
            f'<tuv xml:lang="en"><seg>{left}</seg></tuv><tuv xml:lang="fr"><seg>{right}</seg></tuv>'
            f'{extra}</tu></body></tmx>').encode()


def report(left="", right="", **kw):
    return list(audit(io.BytesIO(fixture(left, right, **kw))))[0]


def kinds(row):
    return [item["code"] for item in row["findings"]]


class InlineTests(unittest.TestCase):
    def test_parcel_acceptance(self):
        with (ROOT / "examples/parcel.tmx").open("rb") as stream:
            rows = list(audit(stream))
        self.assertEqual([r["status"] for r in rows], ["pass", "defect", "review", "review"])
        item, = rows[1]["findings"]
        self.assertEqual((item["code"], item["side"], item["i"], item["paths"]),
                         ("unclosed-bpt", "target", "7", ["seg/bpt[2]"]))
        self.assertEqual(rows[0]["target_codes"][0]["mate"], "seg/ept[1]")
        for r in rows:
            for side in ("source", "target"):
                seg = ET.fromstring(r[side + "_xml"])
                for code in r[side + "_codes"]:
                    node = seg.find(code["path"].removeprefix("seg/"))
                    self.assertEqual(node.tag, code["tag"])

    def test_allowed_overlapping_ranges(self):
        seg = '<bpt i="1" x="3"/><bpt i="2" x="4"/><ept i="1"/><ept i="2"/>'
        self.assertEqual(report(seg, seg)["status"], "pass")

    def test_nested_subflow_and_scope(self):
        left = '<ph x="1"><sub><bpt i="3" x="2"/>Loop<ept i="3"/></sub></ph>'
        right = '<ph x="1"><sub><bpt i="8" x="2"/>Boucle</sub></ph><ept i="8"/>'
        self.assertEqual(report(left, left)["status"], "pass")
        row = report(left, right)
        self.assertEqual(set(kinds(row)), {"unclosed-bpt", "orphan-ept"})
        self.assertEqual(row["findings"][1]["paths"], ["seg/ept[1]"])

    def test_local_defects(self):
        for seg, code in [
            ('<bpt i="2" x="1"/><bpt i="2" x="3"/><ept i="2"/>', "duplicate-i"),
            ('<bpt i="2" x="1"/><ept i="2"/><ept i="2"/>', "duplicate-ept"),
            ('<ept i="2"/><bpt i="2" x="1"/>', "reversed-pair"),
            ('<it pos="open" x="1"/>', "invalid-pos"),
            ('<ph x="pear"/>', "invalid-x"), ('<ept/>', "invalid-i")]:
            with self.subTest(code=code):
                self.assertIn(code, kinds(report("", seg)))

    def test_numeric_identity_and_hi(self):
        self.assertEqual(report('<hi x="001">red</hi>', '<hi x="1">rouge</hi>')["status"], "pass")

    def test_explicit_type_change(self):
        row = report('<ph x="2" type="image"/>', '<ph x="2" type="date"/>')
        self.assertEqual(kinds(row), ["type-change"])
        self.assertEqual(report('<ph x="2" type="image"/>', '<ph x="2"/>')["status"], "pass")

    def test_counts_and_type_direction(self):
        a = '<ph x="7"/><it x="4" pos="end"/>'
        b = '<ph x="7"/><ph x="7"/><it x="4" pos="begin"/>'
        row = report(a, b)
        self.assertEqual(kinds(row).count("reused-x"), 1)
        changes = [(f["tag"], f["code"], f["source_count"], f["target_count"])
                   for f in row["findings"] if f["level"] == "difference"]
        self.assertCountEqual(changes, [("it","extra-anchor",0,1), ("it","missing-anchor",1,0),
                                        ("ph","extra-anchor",1,2)])
        self.assertEqual(report('<hi x="7"/>', '<ph x="7"/>')["status"], "difference")

    def test_uncertainty_is_scoped(self):
        row = report('<ph x="8"/><hi x="3"/>','<ph/>')
        self.assertIn("possible-missing", kinds(row))
        self.assertIn("missing-anchor", kinds(row))
        self.assertEqual(report('<ph x="1"/>', '<ph/>')["status"], "review")
        row = report('<ph x="1"/><ph x="1"/><ph x="1"/>','<ph/>')
        confirmed = next(f for f in row["findings"] if f["code"] == "missing-anchor")
        self.assertEqual(confirmed["confirmed_count"], 2)

    def test_target_rule_does_not_relax_local_checks(self):
        rules = read_rules(ROOT / "examples/fr-rules.json")
        data = fixture('<ph x="4"/>', '', extra='<tuv xml:lang="de"><seg/></tuv>')
        rows = list(audit(io.BytesIO(data), rules=rules))
        self.assertEqual([r["status"] for r in rows], ["accepted", "difference"])
        data = fixture('<ph x="4"/>', '<ept i="123"/>')
        self.assertEqual(list(audit(io.BytesIO(data), rules=rules))[0]["status"], "defect")

    def test_missing_and_duplicate_variants(self):
        data = fixture(extra='<tuv xml:lang="FR"><seg/></tuv><tuv><seg/></tuv>')
        rows = list(audit(io.BytesIO(data), targets=["fr", "de"]))
        self.assertEqual(kinds(rows[0]), ["duplicate-tuv", "missing-lang"])
        self.assertEqual(kinds(rows[1]), ["missing-tuv", "missing-lang"])

    def test_lang_selection_and_all(self):
        data = fixture(source="*all*")
        with self.assertRaisesRegex(ValueError,"--source"):
            list(audit(io.BytesIO(data)))
        row, = audit(io.BytesIO(data), "FR", ["EN"])
        self.assertEqual((row["source_lang"],row["target_lang"]), ("fr", "en"))
        row = report(tuattr='srclang="fr"')
        self.assertEqual((row["source_lang"], row["target_lang"]), ("fr", "en"))

    def test_invalid_structure(self):
        samples = [b"<tmx/>", b'<tmx version="1.4"><body/></tmx>',
                   b'<tmx version="1.4"><header/><other/></tmx>']
        for data in samples:
            with self.subTest(data=data), self.assertRaises(ValueError):
                list(audit(io.BytesIO(data)))


class CliTests(unittest.TestCase):
    def run_cli(self, *args, cwd):
        return subprocess.run([sys.executable, "-B", str(ROOT / "stitches.py"), *args],
                              cwd=cwd, capture_output=True, text=True)

    def test_csv_json_and_clean_directory(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            fixture_path = ROOT / "examples/parcel.tmx"
            a = self.run_cli(fixture_path, "--target", "FR", "--format", "csv", cwd=temp)
            b = self.run_cli(fixture_path, "--target", "fr", cwd=temp)
            self.assertEqual((a.returncode, b.returncode), (0, 0))
            csvrows = list(csv.DictReader(io.StringIO(a.stdout)))
            parsed = [json.loads(line) for line in b.stdout.splitlines()]
            self.assertEqual(len(parsed), 2)
            for row, orig in zip(csvrows, parsed):
                self.assertEqual(json.loads(row["findings"]), orig["findings"])
                self.assertEqual(json.loads(row["source_codes"]), orig["source_codes"])
                self.assertEqual(row["target_xml"], orig["target_xml"])

    def test_atomic_output_and_input_preservation(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            folder = Path(temp)
            path = folder / "broken.tmx"
            path.write_bytes(fixture()[:-5])
            output = folder / "old.jsonl"
            output.write_text("prior report")
            result = self.run_cli(path, "-o", output, cwd=temp)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_text(), "prior report")
            data = path.read_bytes()
            result = self.run_cli(path, "-o", path, cwd=temp)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(len(list(folder.iterdir())), 2)

    def test_invalid_rules(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            rules = Path(temp) / "rules.json"
            rules.write_text('[{"target":"fr"}]')
            r = self.run_cli(ROOT / "examples/parcel.tmx", "--rules", rules, cwd=temp)
            self.assertEqual(r.returncode,2)
            self.assertIn("规则", r.stderr)


if __name__ == "__main__":
    unittest.main()
