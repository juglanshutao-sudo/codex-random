import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit import compare, ingest
from identifiers import classify

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class RollTest(unittest.TestCase):
    def test_organization_can_conflict_with_person_on_same_work(self):
        from audit import quarantine_collisions
        ident = "9999-0000-0000-0019"
        works = [{"DOI":"10.0000/a", "author":[{"family":"Lena", "ORCID":ident},
                 {"name":"Survey", "ORCID":"https://orcid.org/" + ident}]},
                 {"DOI":"10.0000/b", "author":[{"family":"Max", "ORCID":ident}]}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "works.json")
            path.write_text(json.dumps(works))
            rows, _ = ingest([path])
            conflicts = quarantine_collisions(rows)
            self.assertEqual([r["position"] for r in conflicts], [1, 2])
            self.assertEqual({(r["doi"], r["orcid"]) for r in conflicts}, {("10.0000/a", ident)})
            self.assertEqual(rows[1]["orcid"], "")
            self.assertNotEqual(rows[0]["entity"], rows[2]["entity"])
            self.assertFalse(compare(rows)[0])

    def test_check_digit_vectors_and_hosts(self):
        for value in ("https://orcid.org/0000-0002-1694-233X", "000000021694233x"):
            self.assertEqual(classify(value), ("valid", "0000-0002-1694-233X"))
        for raw in ("https://example.net/0000-0002-1694-233X", "０000-0002-1694-233X",
                    "0000-00021694-233X", "https://orcid.org.evil/0000-0002-1694-233X"):
            self.assertEqual(classify(raw), ("bad_format", ""))
        self.assertEqual(classify("0000-0002-1825-0098"), ("bad_checksum", ""))
        self.assertEqual(classify(" "), ("missing", ""))

    def test_evidence_and_unmerged_homonyms(self):
        rows, works = ingest([EXAMPLES / "control.json"])
        self.assertEqual([w["signatures"] for w in works], [3, 3, 1])
        self.assertEqual(rows[0]["entity"], rows[3]["entity"])
        self.assertEqual(len({rows[i]["entity"] for i in [0, 4, 6]}), 3)
        self.assertNotEqual(rows[1]["entity"], rows[5]["entity"])
        self.assertEqual(rows[0]["authenticated"], "false")
        self.assertEqual(rows[3]["authenticated"], "")
        self.assertEqual(rows[2]["kind"], "organization")
        variants, ambiguities = compare(rows)
        self.assertEqual({r["spelling"] for r in variants}, {"Aya Lin", "綾 林"})
        self.assertEqual([(r["comparison"], r["position"]) for r in ambiguities],
                         [("aya lin",1), ("aya lin",2), ("aya lin",1), ("sam vale",2), ("sam vale",3)])

    def test_cli_real_report_and_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp, "out")
            args = [sys.executable, "-B", str(ROOT / "audit.py"), str(EXAMPLES / "public-crossref.json"),
                    "-o", str(out)]
            result = subprocess.run(args, check=True, capture_output=True, text=True)
            summary = json.loads((out / "summary.json").read_text())
            self.assertEqual(summary, json.loads(result.stdout))
            self.assertEqual(summary["signatures"], 63)
            self.assertEqual(summary["orcid_status"], {"valid":18, "missing":45})
            sources = json.loads((EXAMPLES / "public-crossref.json").read_text())["message"]["items"]
            with (out / "signatures.csv").open(newline="") as stream:
                signatures = list(csv.DictReader(stream))
            self.assertEqual(len(signatures), 63)
            for row in signatures:
                work = sources[int(row["item"])-1]
                author = work["author"][int(row["position"])-1]
                self.assertEqual((row["doi"], row["given"], row["raw_orcid"]),
                                 (work["DOI"], author["given"], author.get("ORCID", "")))
            rerun = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(rerun.returncode, 2)
            self.assertIn("already exists", rerun.stderr)

    def test_same_work_collision_keeps_slots_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp, "audit")
            args = [sys.executable, "-B", str(ROOT / "audit.py"), str(EXAMPLES / "control.json"),
                    str(EXAMPLES / "clash.json"), "-o", str(out)]
            result = subprocess.run(args, check=True, capture_output=True, text=True)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["quarantined_signatures"], 2)
            self.assertEqual(summary["same_work_orcid_conflicts"], 1)
            def read(name):
                with (out / name).open(newline="") as stream:
                    return list(csv.DictReader(stream))
            conflict = read("id_conflicts.csv")
            self.assertEqual([r["authenticated"] for r in conflict], ["true", "false"])
            self.assertEqual({r["positions"] for r in conflict}, {"1 2"})
            self.assertEqual({r["entity"] for r in conflict},
                             {"slot:10.0000/control-clash#1", "slot:10.0000/control-clash#2"})
            self.assertEqual({r["spelling"] for r in read("variants.csv")}, {"Aya Lin", "綾 林"})
            assigned = [r for r in read("signatures.csv") if r["orcid"] == "9999-0000-0000-0019"]
            self.assertEqual(len(assigned), 4)
            self.assertEqual(len({r["entity"] for r in assigned}), 3)

    def test_bad_inputs_leave_no_report(self):
        for source in ({"DOI":"bad"}, {"DOI":"10.0000/a","author":{}},
                       {"DOI":"10.0000/a","author":[1]}, [], None):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as temp:
                path = Path(temp, "input.json")
                path.write_text(json.dumps(source))
                out = Path(temp, "out")
                cmd = [sys.executable, "-B", str(ROOT / "audit.py"), str(path), "-o", str(out)]
                if source == []:
                    self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
                else:
                    self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
                    self.assertFalse(out.exists())

    def test_duplicate_doi_and_zero_byline(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "works.json")
            path.write_text(json.dumps({"message":{"DOI":"10.0000/ABC"}}))
            rows, works = ingest([path])
            self.assertEqual(rows, [])
            self.assertEqual(works[0]["doi"], "10.0000/abc")
            with self.assertRaisesRegex(ValueError, "duplicate DOI"):
                ingest([path, path])


if __name__ == "__main__":
    unittest.main()
