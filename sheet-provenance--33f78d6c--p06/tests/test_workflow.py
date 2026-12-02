import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "palmer"


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.bundle = self.d / "stack.zip"

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(ROOT / "sheet_provenance.py"), *map(str, args)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if ok else 2, p.stderr)
        return p

    def custom(self, raw, mapping=None, **overrides):
        (self.d / "a.csv").write_bytes(raw)
        src = dict(id="a", path="a.csv", delimiter=",", encoding="utf-8-sig",
                   map={"id": "id", "label": "v", "note": None} if mapping is None else mapping)
        src.update(overrides)
        (self.d / "config.json").write_text(json.dumps(dict(fields=["id", "v"], sources=[src])))
        return self.d / "config.json"

    def test_palmer(self):
        self.cli("assemble", DEMO / "mapping.json", self.bundle)
        self.cli("verify", self.bundle)
        self.cli("export", self.bundle, self.d / "merged.csv")
        with (self.d / "merged.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 344)
        self.assertEqual(sum(r["species"] == "Adelie" for r in rows), 152)
        self.assertTrue(all(r["sex"] == "" for r in rows if r["_source"] == "2008"))
        # Check every exported measurement against the independently parsed upstream file.
        with (DEMO / "upstream.csv").open(newline="") as f:
            upstream = list(csv.DictReader(f))
        for year in ("2007", "2008", "2009"):
            expected = [r for r in upstream if r["year"] == year]
            observed = [r for r in rows if r["_source"] == year]
            self.assertEqual(len(observed), len(expected))
            for n, (actual, original) in enumerate(zip(observed, expected), 2):
                self.assertEqual(actual["_record"], str(n))
                for key, value in original.items():
                    self.assertEqual(actual[key], "" if (year, key) == ("2008", "sex") else value)
        for s in json.loads((DEMO / "mapping.json").read_text())["sources"]:
            out = self.d / s["path"]
            self.cli("restore", self.bundle, s["id"], out)
            self.assertEqual(out.read_bytes(), (DEMO / s["path"]).read_bytes())
        self.cli("assemble", DEMO / "mapping.json", self.d / "second.zip")
        self.assertEqual(self.bundle.read_bytes(), (self.d / "second.zip").read_bytes())

    def test_mixed_newlines_bom_quotes_missing_final_newline(self):
        raw = b'\xef\xbb\xbfid,label,note\r\n"007","x,\ry\r\nz","a""b"\n002,,NA'
        self.cli("assemble", self.custom(raw), self.bundle)
        self.cli("restore", self.bundle, "a", self.d / "restored")
        self.assertEqual(raw, (self.d / "restored").read_bytes())
        with zipfile.ZipFile(self.bundle) as z:
            self.assertEqual(set(z.namelist()), {"manifest.json", "table.csv"})
            rows = list(csv.reader(io.StringIO(z.read("table.csv").decode(), newline="")))
        self.assertEqual(rows[1], ["a", "2", "2", "4", "007", "x,\ry\r\nz"])
        self.assertEqual(rows[2], ["a", "3", "5", "5", "002", ""])

    def test_header_only_and_utf8_sig_without_bom(self):
        raw = b'id,label,note'
        self.cli("assemble", self.custom(raw), self.bundle)
        self.cli("restore", self.bundle, "a", self.d / "restored")
        self.assertEqual(raw, (self.d / "restored").read_bytes())

    def test_existing_destination_and_unknown_source(self):
        self.cli("assemble", self.custom(b'id,label,note\na,b,c'), self.bundle)
        out = self.d / "existing"
        out.write_bytes(b"important")
        self.cli("export", self.bundle, out, ok=False)
        self.assertEqual(out.read_bytes(), b"important")
        self.cli("restore", self.bundle, "absent", self.d / "missing", ok=False)
        self.assertFalse((self.d / "missing").exists())

    def test_malformed_input(self):
        for raw in [b'id,label,label', b'id,label,note\na,b', b'id,label,note\na,b,c,d',
                    b'id,label,note\na,"oops', b'id,label,note\na,b"c,d',
                    b'id,label,note\r\n\r\n', b'', b'\xff']:
            with self.subTest(raw=raw):
                self.cli("assemble", self.custom(raw), self.bundle, ok=False)
                self.assertFalse(self.bundle.exists())

    def test_ambiguous_and_unknown_targets(self):
        for mapping in [{"id": "v", "label": "v", "note": None},
                        {"id": "id", "label": "missing", "note": None}, {"id": "id"}]:
            self.cli("assemble", self.custom(b'id,label,note', mapping), self.bundle, ok=False)

    def test_long_fields_through_every_entrypoint(self):
        for width in (131072, 131073, 262144):
            with self.subTest(width=width):
                # One mapped and one source-only field exercise both ingestion and reopen.
                annotation = ("雪" * (width - 3)) + "\r\nX"
                raw = ('id,label,note\n007,"' + annotation + '",' + 'y' * width).encode()
                config = self.custom(raw)
                bundle = self.d / f"large-{width}.zip"
                merged = self.d / f"large-{width}.csv"
                restored = self.d / f"large-{width}.original"
                self.cli("assemble", config, bundle)
                (self.d / "a.csv").unlink()
                self.cli("verify", bundle)
                report = json.loads(self.cli("trace", bundle, "a", "2").stdout)
                self.assertEqual(report["columns"][1]["value"], annotation)
                self.assertEqual(report["columns"][2]["value"], "y" * width)
                self.cli("export", bundle, merged)
                self.assertIn(annotation.encode(), merged.read_bytes())
                self.cli("restore", bundle, "a", restored)
                self.assertEqual(restored.read_bytes(), raw)
                self.cli("export", bundle, merged, ok=False)
                self.assertIn(annotation.encode(), merged.read_bytes())

    def test_trace_explains_source_only_absent_and_empty(self):
        raw = b'id,label,note\r\n"007",,"one\r\ntwo"\r\n'
        config = self.custom(raw)
        spec = json.loads(config.read_text())
        spec["fields"].append("uncollected")
        config.write_text(json.dumps(spec))
        self.cli("assemble", config, self.bundle)
        (self.d / "a.csv").unlink()
        report = json.loads(self.cli("trace", self.bundle, "a", "2").stdout)
        self.assertEqual(report["source"], "a")
        self.assertEqual(report["record"], 2)
        self.assertEqual(report["physical_lines"], [2, 3])
        self.assertEqual(report["absent_fields"], ["uncollected"])
        self.assertEqual(report["columns"], [
            {"header": "id", "field": "id", "value": "007"},
            {"header": "label", "field": "v", "value": ""},
            {"header": "note", "field": None, "value": "one\r\ntwo"}])
        for source, record in [("a", "1"), ("a", "3"), ("unknown", "2")]:
            failure = self.cli("trace", self.bundle, source, record, ok=False)
            self.assertFalse(failure.stdout)
            self.assertTrue(failure.stderr)

    def test_trace_checks_the_whole_bundle_before_emitting_json(self):
        with zipfile.ZipFile(DEMO / "observations.zip") as archive:
            manifest = json.loads(archive.read("manifest.json"))
            table = archive.read("table.csv")
        manifest["sources"][-1]["sha256"] = "0" * 64
        with zipfile.ZipFile(self.bundle, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("table.csv", table)
        failure = self.cli("trace", self.bundle, "2007", "2", ok=False)
        self.assertIn("source digest mismatch", failure.stderr)
        self.assertFalse(failure.stdout)

    def test_tampering(self):
        self.cli("assemble", self.custom(b'id,label,note\na,b,c'), self.bundle)
        with zipfile.ZipFile(self.bundle) as z:
            members = {k: z.read(k) for k in z.namelist()}
        for name, before, after in [("table.csv", b',a,b', b',a,x'),
                                    ("manifest.json", b'["c"]', b'["z"]')]:
            broken = self.d / "broken.zip"
            self.assertIn(before, members[name])
            with zipfile.ZipFile(broken, "w") as z:
                for k, v in members.items():
                    z.writestr(k, v.replace(before, after) if k == name else v)
            self.cli("restore", broken, "a", self.d / "restored", ok=False)
            self.assertFalse((self.d / "restored").exists())


if __name__ == "__main__":
    unittest.main()
