import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rds

def sample(name, at=None):
    return rds.capture((ROOT / "examples" / (name + ".hex")).read_bytes(), at)

class Assembly(unittest.TestCase):
    def test_real_broadcasts(self):
        for name, expected, end in [("jack","JACK 96.9","CR"), ("krka","PRIJETNO POSLUSANJE RADIA KRKA","capacity"), ("vega","Vega Kväll","capacity")]:
            with self.subTest(name=name):
                row = sample(name).messages[0].report()
                self.assertEqual((row["text"], row["boundary"], row["status"]), (expected, end, "ready"))

    def test_every_jack_order(self):
        lines=(ROOT/"examples/jack.hex").read_bytes().splitlines()[1:]
        for order in itertools.permutations(lines):
            cap=rds.capture(b"\n".join(order))
            self.assertEqual(cap.messages[0].report()["text"], "JACK 96.9")

    def test_interleaved_flag_and_width(self):
        cap=sample("shift")
        rows=[m.report() for m in cap.messages]
        self.assertEqual([r["id"] for r in rows], ["A501.1","B702.1","A501.2","A501.3"])
        self.assertEqual([r["status"] for r in rows], ["ready","ready","conflict","partial"])
        self.assertEqual([r["text"] for r in rows[:2]], ["NEWS PM","HI"])
        self.assertEqual(rows[2]["conflict_offsets"], [1])
        self.assertEqual(rows[3]["missing_addresses"], [0])
        self.assertEqual(rows[0]["cells"][5]["choices"], [{"hex":"50","lines":[3]}])
        self.assertEqual(rows[0]["cells"][5]["wire"], "C.lo")
        self.assertEqual(rows[1]["cells"][0]["wire"], "D.hi")

    def test_replay_cursor(self):
        before=sample("shift",3)
        row=before.messages[0].report()
        self.assertEqual((row["status"],row["missing_addresses"]),("partial",[0]))
        self.assertEqual(sample("shift",6).messages[0].report()["status"], "ready")

    def test_repeats_and_tail_after_cr(self):
        cap=rds.capture(b"A3012000410D466F\nA301 2000 410D 0000\nA301 2001 FFFF FFFF")
        row=cap.messages[0].report()
        self.assertEqual((row["text"],row["status"]),("A","ready"))
        self.assertEqual(row["cells"][1]["choices"],[{"hex":"0D","lines":[1,2]}])

    def test_competing_termination(self):
        row=rds.capture(b"A301 2000 410D 2020\nA301 2000 4142 430D").messages[0].report()
        self.assertEqual(row["status"],"conflict")
        self.assertIn(1,row["conflict_offsets"])

    def test_control_character_stays_visible(self):
        row=rds.capture(b"A301 2000 4100 420D").messages[0].report()
        self.assertEqual((row["status"], row["unsupported_offsets"]),("unsupported",[1]))

    def test_cr_at_zero(self):
        row=rds.capture(b"A301 2000 0D00 0000").messages[0].report()
        self.assertEqual((row["status"],row["text"]),("ready",""))

    def test_rejects_truncated_block(self):
        with self.assertRaisesRegex(ValueError,"line 3"):
            rds.capture(b"\n# retained line number\n1234 2000 33 4554")

    def test_flag_toggles_back(self):
        cap=rds.capture(b"A301 2000 4141 4141\nA301 2010 420D 2020\nA301 2001 430D 2020")
        self.assertEqual([m.report()["status"] for m in cap.messages],["partial","ready","partial"])

class Workflow(unittest.TestCase):
    def invoke(self,*args):
        return subprocess.run([sys.executable,"-B",str(ROOT/"desk.py"),*map(str,args)],capture_output=True,text=True)

    def test_verify_and_reject_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=ROOT/"examples/shift.hex"
            export=Path(tmp)/"edition.json"
            self.assertEqual(self.invoke("export",source,"A501.1","-o",export).returncode,0)
            self.assertEqual(self.invoke("verify",source,export).returncode,0)
            doc=json.loads(export.read_text())
            doc["messages"][0]["text"]="NEWS AM"
            export.write_text(json.dumps(doc))
            self.assertNotEqual(self.invoke("verify",source,export).returncode,0)

    def test_conflicting_duplicate_edition_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = ROOT / "examples/shift.hex"
            edition = Path(tmp) / "edition.json"
            self.assertEqual(self.invoke("export", source, "A501.1", "-o", edition).returncode, 0)
            original = edition.read_text()
            self.assertIn('"text":', original)
            edition.write_text(original.replace('"text":', '"text":"other wording", "text":', 1))
            result = self.invoke("verify", source, edition)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duplicate", result.stderr)

    def test_held_selection_does_not_publish_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            export=Path(tmp)/"edition.json"
            result=self.invoke("export",ROOT/"examples/shift.hex","A501.1","A501.2","-o",export)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(export.exists())

class EditorialBoundaries(unittest.TestCase):
    def invoke(self,*args):
        return Workflow().invoke(*args)

    def test_split_releases_only_supported_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            capture = ROOT/"examples/shift.hex"
            proof = Path(tmp)/"proof.json"
            flags = ["--split","A501@10=Transmitter log lists OVEN at this group"]
            listed = self.invoke("list",capture,*flags)
            self.assertEqual(listed.returncode,0,listed.stderr)
            self.assertRegex(listed.stdout,r"A501\.2[^\n]+partial")
            self.assertRegex(listed.stdout,r"A501\.3[^\n]+ready[^\n]+OVEN")
            wrote = self.invoke("export",capture,"A501.3","-o",proof,*flags)
            self.assertEqual(wrote.returncode,0,wrote.stderr)
            doc=json.loads(proof.read_text())
            self.assertEqual(doc["format"],"rds-typesetter/edition-2")
            self.assertEqual(doc["splits"],[{"pi":"A501","line":10,"reason":"Transmitter log lists OVEN at this group"}])
            self.assertEqual(doc["messages"][0]["text"],"OVEN")
            self.assertEqual(doc["messages"][0]["cells"][1]["choices"],[{"hex":"56","lines":[10]}])
            self.assertEqual(self.invoke("verify",capture,proof).returncode,0)
            doc["splits"][0]["line"] = 11
            proof.write_text(json.dumps(doc))
            self.assertNotEqual(self.invoke("verify",capture,proof).returncode,0)

    def test_anchors_are_checked(self):
        for flag in ["BBBB@10=test","A501@4=test","A501@5=test","A501@9=test","A501@99=test",
                     "A501@10=","B702@4=test","B702@7=bad\nreason"]:
            with self.subTest(flag=flag):
                result=self.invoke("list",ROOT/"examples/shift.hex","--split",flag)
                self.assertNotEqual(result.returncode,0)
        duplicate=self.invoke("list",ROOT/"examples/shift.hex","--split","A501@10=one","--split","A501@10=two")
        self.assertNotEqual(duplicate.returncode,0)

    def test_replay_marks_manual_boundary(self):
        replay=self.invoke("replay",ROOT/"examples/shift.hex","--split","A501@10=operator note")
        self.assertIn("operator note",replay.stdout)
        old=self.invoke("list",ROOT/"examples/shift.hex","--at","6","--split","A501@10=later")
        self.assertEqual(old.returncode,0,old.stderr)
        self.assertNotIn("A501.3",old.stdout)
