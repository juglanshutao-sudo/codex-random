import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from review import SHEET, prepare, reconcile
from screen import report, run

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT/"examples"/"occurrence.txt"
SITES = ROOT/"examples"/"institutions.csv"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class DecisionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run = self.root/"run"
        self.sheet = self.root/"sheet"
        self.out = self.root/"out"
        run(OBS,SITES,self.run,100)
        prepare(self.run,self.sheet)
        self.edits = read(self.sheet/"decisions.csv")

    def save(self, edits):
        with report(self.sheet/"decisions.csv", SHEET) as writer:
            writer.writerows(edits)

    def test_cli_partial_decisions_and_continuation(self):
        self.edits[0].update(disposition="retain",reviewer="AB",decision_reason="Garden label,\rconfirmed")
        self.edits[1].update(disposition="defer",reviewer="AB",decision_reason="Need label image")
        # An omitted worksheet row remains open just like a blank line of decision cells.
        self.save(self.edits[:2])
        command = [sys.executable,"-B", str(ROOT/"review.py"), "apply", str(self.run),str(self.sheet),str(self.out)]
        self.assertEqual(subprocess.run(command,capture_output=True).returncode,0)
        resolved, pending = read(self.out/"resolved.csv"), read(self.out/"unresolved.csv")
        self.assertEqual(len(resolved),1)
        self.assertEqual(resolved[0]["decision_reason"],"Garden label,\rconfirmed")
        self.assertEqual(len(pending),7)
        self.assertEqual(pending[0]["disposition"],"defer")
        self.assertEqual(read(self.run/"review.csv")[0]["status"],"flagged")
        resumed = read(self.out/"decisions.csv")
        self.assertEqual(len(resumed),8)
        resumed[1].update(disposition="correction_required",decision_reason="Checked sheet image", reviewer="CD")
        with report(self.out/"decisions.csv",SHEET) as writer:
            writer.writerows(resumed)
        reconcile(self.run,self.out,self.root/"second")
        self.assertEqual(len(read(self.root/"second"/"resolved.csv")),2)
        self.assertEqual(len(read(self.root/"second"/"unresolved.csv")),6)

    def test_invalid_decisions_are_atomic(self):
        invalid = [
            ([self.edits[0]]*2,"duplicate decision"),
            ([dict(self.edits[0],row="3")],"outside screening review queue"),
            ([dict(self.edits[0],gbifID="changed")],"identity or screening context changed"),
            ([dict(self.edits[0],run_sha256="old")],"stale run_sha256"),
            ([dict(self.edits[0],disposition="retain", reviewer="A")],"reviewer and reason"),
            ([dict(self.edits[0],disposition="fix")],"unknown disposition"),
            ([dict(self.edits[0],decision_reason="a note")],"disposition is required"),
        ]
        for edited, message in invalid:
            self.save(edited)
            with self.subTest(message=message), self.assertRaisesRegex(ValueError,message):
                reconcile(self.run,self.sheet,self.out)
            self.assertFalse(self.out.exists())

    def test_changed_radius_or_modified_evidence(self):
        changed = self.root/"wider"
        run(OBS,SITES,changed,120)
        with self.assertRaisesRegex(ValueError,"stale sheet"):
            reconcile(changed,self.sheet,self.out)
        with (self.run/"matches.csv").open("a") as stream:
            stream.write("changed\n")
        with self.assertRaisesRegex(ValueError,"stale sheet"):
            reconcile(self.run,self.sheet,self.out)
        self.assertFalse(self.out.exists())

    def test_empty_public_queue_and_gbif_fossils(self):
        fossils = self.root/"fossils"
        run(ROOT/"examples"/"nhm-fossils"/"occurrence.tsv",SITES,fossils,100)
        records = read(fossils/"records.csv")
        self.assertEqual(len(records),4)
        self.assertTrue(all(r["status"]=="uncertainty_review" for r in records))
        self.assertEqual(read(fossils/"matches.csv"),[])
        obs = self.root/"empty.csv"
        obs.write_text("gbifID,decimalLatitude,decimalLongitude\n")
        run(obs,SITES,self.root/"empty",100)
        prepare(self.root/"empty",self.root/"blank")
        reconcile(self.root/"empty",self.root/"blank",self.out)
        self.assertEqual(json.loads((self.out/"reconciliation.json").read_text())["queue_rows"],0)
