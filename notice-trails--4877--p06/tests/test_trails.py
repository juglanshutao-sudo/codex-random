"""Run from the project directory: python3 -B -m unittest discover -s tests -v"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import notice_trails as trails

ROOT = Path(__file__).resolve().parents[1]
SNAPS = sorted((ROOT / "examples/snapshots").glob("*.json"))
BIB = ROOT / "examples/bibliography.txt"


def work_list(works):
    return json.dumps({"status": "ok", "message-type": "work-list", "message": {"items": works}}).encode()


def index(works):
    data = trails.Index()
    data.read(Path("fixture.json"), work_list(works))
    return data


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "notice_trails.py"), *map(str, args)],
                          capture_output=True, text=True)


class Acceptance(unittest.TestCase):
    def test_pinned_dossier_reopens_and_every_witness_points_to_original(self):
        saved = json.loads((ROOT / "evidence/dossier.json").read_text())
        self.assertEqual(saved, trails.build(BIB, list(reversed(SNAPS))))
        source_map = {src["id"]: src for src in saved["snapshots"]}
        self.assertEqual(len(saved["links"]), 3)
        self.assertEqual(sum(len(e["witnesses"]) for e in saved["links"]), 8)
        for edge in saved["links"]:
            for witness in edge["witnesses"]:
                file = ROOT / "examples/snapshots" / source_map[witness["source"]]["name"]
                value = json.loads(file.read_text())
                for part in witness["pointer"][1:].split("/"):
                    value = value[int(part)] if isinstance(value, list) else value[part]
                peer = edge["affected_work"] if witness["field"] == "update-to" else edge["notice"]
                self.assertEqual(value["DOI"], peer)
                self.assertEqual(value["source"], witness["reported_by"])

    def test_real_concern_keeps_both_dates_without_changing_type(self):
        report = trails.build(BIB, SNAPS)
        edge = next(e for e in report["links"] if e["types"] == ["expression_of_concern"])
        self.assertEqual(edge["dates"], ["2026-02-13", "2026-05-01"])
        self.assertEqual(edge["review"], ["multiple reported dates"])

    def test_scope_including_unseen_works_and_notice_itself(self):
        report = trails.build(BIB, SNAPS)
        entries = {e["doi"]: e for e in report["citations"]}
        self.assertEqual(entries["10.1177/17588359231172420"]["as_affected_work"], [])
        self.assertEqual(entries["10.1177/17588359231172420"]["as_notice"], ["L3"])
        self.assertEqual(entries["10.1088/1361-6595/aaebdb"]["coverage"], "linked without local record")
        self.assertEqual(entries["10.1088/1361-6595/aaebdb"]["bibliography_lines"], [5, 8])
        self.assertEqual(entries["10.3789/niso-rp-45-2024"]["coverage"], "record without resolved links")
        self.assertEqual(entries["10.5555/12345678"]["coverage"], "absent from snapshots")

    def test_directness_many_targets_and_a_correction_of_a_notice(self):
        def linked(peer, kind):
            return {"DOI": peer, "type": kind}
        records = [{"DOI": "10.9999/n", "update-to": [linked("10.9999/a", "retraction"),
                                                       linked("10.9999/b", "retraction")]},
                   {"DOI": "10.9999/c", "update-to": [linked("10.9999/n", "correction")]}]
        data = index(records)
        dossier = data.dossier({"10.9999/a": [1]}, {})
        self.assertEqual([(e["notice"], e["affected_work"]) for e in dossier["links"]],
                         [("10.9999/n", "10.9999/a")])
        central = data.dossier({"10.9999/n": [1]}, {})["citations"][0]
        self.assertEqual((len(central["as_notice"]), len(central["as_affected_work"])), (2, 1))

    def test_unresolved_fields_and_in_situ_links(self):
        data = index([{"DOI": "10.9999/a", "update-to": [None, {}, {"DOI": "10.9999/a"}],
                       "updated-by": "malformed"}])
        report = data.dossier({"10.9999/a": [1]}, {})
        self.assertTrue(report["citations"][0]["has_unresolved_assertions"])
        self.assertEqual(len(report["snapshot_issues"]), 3)
        self.assertIn("same DOI on both ends", report["links"][0]["review"])
        self.assertIn("missing or unreadable type in witness", report["links"][0]["review"])
        self.assertEqual(report["links"][0]["witnesses"][0]["pointer"], "/message/items/0/update-to/2")

    def test_competing_type_and_reverse_direction_remain_visible(self):
        data = index([{"DOI": "10.9999/n", "update-to": [{"DOI": "10.9999/w", "type": "correction"}]},
                      {"DOI": "10.9999/w", "updated-by": [{"DOI": "10.9999/n", "type": "retraction"}],
                       "update-to": [{"DOI": "10.9999/n", "type": "addendum"}]}])
        edges = data.dossier({"10.9999/n": [1]}, {})["links"]
        self.assertEqual(len(edges), 2)
        self.assertIn("multiple reported types", edges[0]["review"])
        self.assertTrue(all("links reported in both directions" in e["review"] for e in edges))

    def test_identifiers_only_fold_ascii_and_decode_url_once(self):
        self.assertEqual(trails.doi_key(" https://DX.DOI.ORG/10.9999/A%23%2520%2FÉ. "), "10.9999/a#%20/É.")
        self.assertNotEqual(trails.doi_key("10.9999/É"), trails.doi_key("10.9999/é"))
        self.assertEqual(trails.doi_key("10.9999/SICI(1997);2-7"), "10.9999/sici(1997);2-7")
        with self.assertRaises(ValueError):
            trails.doi_key("https://doi.org/10.9999/x#unencoded")
        with self.assertRaises(ValueError):
            trails.doi_key("https://other.example/10.9999/x")

    def test_verify_tamper_detection_and_output_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "review.json")
            self.assertEqual(cli("audit", BIB, *SNAPS, "--format", "json", "-o", path).returncode, 0)
            self.assertEqual(cli("verify", path, BIB, *reversed(SNAPS)).returncode, 0)
            data = json.loads(path.read_text())
            data["links"][0]["witnesses"][0]["date"] = "2001-01-01"
            path.write_text(json.dumps(data))
            self.assertEqual(cli("verify", path, BIB, *SNAPS).returncode, 1)
            self.assertEqual(cli("audit", BIB, *SNAPS, "-o", path).returncode, 2)
            self.assertEqual(json.loads(path.read_text()), data)

    def test_failed_inputs_preserve_previous_report(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp, "existing.txt")
            dest.write_text("original")
            file = Path(temp, "bad.json")
            for invalid in ('{}', 'not-json', '{"status": "ok", "status":"ok"}',
                            work_list([{"DOI": "bad"}]).decode()):
                file.write_text(invalid)
                result = cli("audit", BIB, *SNAPS, file, "-o", dest)
                self.assertEqual(result.returncode, 2)
                self.assertIn("bad.json", result.stderr)
            file.write_text("10.9999/good\nbroken DOI\n")
            result = cli("audit", file, *SNAPS, "-o", dest)
            self.assertIn("bad.json:2", result.stderr)
            self.assertEqual(dest.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
