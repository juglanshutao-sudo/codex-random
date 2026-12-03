"""End-to-end contracts tested through the public CLI in disposable datasets."""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
TOP = "task-rest_bold.json"
LOCAL = "sub-01/func/sub-01_task-rest_acq-longtr_bold.json"


class PreviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.raw = self.base / "raw"
        shutil.copytree(PROJECT / "examples/raw", self.raw)
        self.proposal = self.base / "proposal.json"
        shutil.copyfile(PROJECT / "examples/proposal.json", self.proposal)
        self.out = self.base / "results"

    def put(self, rel, value):
        dest = self.raw / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(value), encoding="utf-8")

    def cli(self, target=TOP, key=None, status=0):
        args = [sys.executable, str(PROJECT / "impact.py"), str(self.raw), target, str(self.proposal),
                "--out", str(self.out)]
        if key is not None:
            args.extend(["--key", key])
        run = subprocess.run(args, capture_output=True, text=True,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(run.returncode, status, run.stdout + run.stderr)
        return run

    def reopen(self):
        with (self.out / "impact.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        return json.loads((self.out / "impact.json").read_text()), rows

    def test_example_export_and_reopen(self):
        self.cli()
        report, rows = self.reopen()
        self.assertEqual(report["counts"], {"value_changed": 1, "protected": 1})
        csv_chains = [json.loads(r["after_chain_json"]) for r in rows]
        self.assertEqual([c[-1]["value"] for c in csv_chains], [.04, 2, .04, 3])
        self.assertEqual([r["after"] for s in report["scans"] for r in s["keys"]], csv_chains)
        self.assertEqual(report["original_sha256"][TOP],
                         hashlib.sha256((self.raw / TOP).read_bytes()).hexdigest())

    def test_same_directory_even_disjoint_keys_is_ambiguous(self):
        self.put("sub-01/func/sub-01_task-rest_bold.json", {"Novel": False})
        self.cli(key="EchoTime", status=1)
        report, rows = self.reopen()
        self.assertEqual(report["counts"], {"unchanged": 1, "ambiguous": 1})
        blocked = report["scans"][1]
        self.assertEqual(set(blocked["groups"][-1]), {LOCAL, "sub-01/func/sub-01_task-rest_bold.json"})
        self.assertEqual(blocked["keys"], [])
        self.assertEqual(rows[1]["after_chain_json"], "")

    def test_sibling_session_participant_task_and_derivatives(self):
        for rel in ("sub-02/func/sub-02_task-rest_bold.nii",
                    "sub-01/ses-a/func/sub-01_ses-a_task-rest_bold.nii",
                    "sub-01/func/sub-01_task-other_bold.nii.gz",
                    "derivatives/extra/sub-01/func/sub-01_task-rest_bold.nii.gz"):
            self.put(rel, {})
        self.put("sub-01/ses-a/sub-01_ses-a_task-rest_bold.json", {"RepetitionTime": 5})
        self.proposal.write_text('{"RepetitionTime": 6}')
        self.cli(target="sub-01/ses-a/sub-01_ses-a_task-rest_bold.json", key="RepetitionTime")
        report, _ = self.reopen()
        self.assertEqual(report["counts"], {"out_of_scope": 4, "value_changed": 1})
        self.assertEqual([s["scan"] for s in report["scans"] if s["target_applies"]],
                         ["sub-01/ses-a/func/sub-01_ses-a_task-rest_bold.nii"])

    def test_source_only_fallback_and_top_level_replacement(self):
        self.put(TOP, {"Config": {"shared": 1, "flag": False}, "Equal": None})
        self.put(LOCAL, {"Config": {"local": 0}, "Equal": None})
        self.proposal.write_text('{"Config": {"local": false}}')
        self.cli(target=LOCAL)
        report, _ = self.reopen()
        config, equal = report["scans"][1]["keys"]
        self.assertEqual(config["before"][-1]["value"], {"local": 0})
        self.assertEqual(config["outcome"], "value_changed")
        self.assertEqual(config["after"][-1]["value"], {"local": False})
        self.assertEqual(equal["outcome"], "source_only")
        self.assertEqual(equal["after"], [{"source": TOP, "value": None}])

    def test_missing_null_false_numeric_and_noop(self):
        self.put(TOP, {"Remove": None, "Different": False, "Same": 1})
        self.proposal.write_text('{"New": null, "Different": 0, "Same": 1.0}')
        self.cli()
        report, _ = self.reopen()
        rows = {r["key"]: r for r in report["scans"][0]["keys"]}
        self.assertEqual(rows["Remove"]["after"], [])
        self.assertEqual(rows["New"]["after"], [{"source": TOP, "value": None}])
        self.assertEqual(report["edited_keys"], ["Different", "New", "Remove"])
        self.assertEqual(rows["Same"]["outcome"], "unchanged")

    def test_invalid_inputs_never_publish(self):
        for data in ('{', '[1]', '{"A": NaN}', '{"A": 1, "A": 2}'):
            with self.subTest(data=data):
                self.proposal.write_text(data)
                self.assertIn("proposal.json", self.cli(status=2).stderr)
                self.assertFalse(self.out.exists())
        self.proposal.write_text("{}")
        (self.raw / LOCAL).write_text("{")
        self.assertIn(LOCAL, self.cli(status=2).stderr)
        self.assertFalse(self.out.exists())

    def test_export_existing_or_raw_refused(self):
        self.cli()
        stamp = (self.out / "impact.json").read_bytes()
        self.proposal.write_text("{}")
        self.cli(status=2)
        self.assertEqual((self.out / "impact.json").read_bytes(), stamp)
        self.out = self.raw / "accidental"
        self.cli(status=2)
        self.assertFalse(self.out.exists())

    def test_empty_dataset_or_derivative_root_rejected(self):
        for scan in self.raw.rglob("*.nii.gz"):
            scan.unlink()
        self.assertIn("no raw BOLD", self.cli(status=2).stderr)
        self.put("dataset_description.json", {"DatasetType": "derivative"})
        self.assertIn("not raw", self.cli(status=2).stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
