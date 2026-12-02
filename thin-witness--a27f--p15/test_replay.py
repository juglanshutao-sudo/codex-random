import json
from pathlib import Path
import tempfile
import unittest

from replay import audit
from thinwitness import create_bundle


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.src = Path(__file__).resolve().parent/"examples/typeproof.pbm"
        self.bundle = Path(self.temp.name)/"result"
        self.report = create_bundle(self.src,self.bundle)

    def save(self):
        (self.bundle/"witness.json").write_text(json.dumps(self.report), encoding="utf-8")

    def test_round_and_pixels(self):
        report,picture = audit(self.src,self.bundle,(1,0))
        self.assertEqual(picture.count("x"),report["steps"][0]["removed"])
        with self.assertRaisesRegex(ValueError,"out of range"): audit(self.src,self.bundle,(999,0))

    def test_swapping_a_run_between_phases_fails(self):
        a,b = self.report["steps"][:2]
        a["runs"][0],b["runs"][0] = b["runs"][0],a["runs"][0]
        self.save()
        with self.assertRaisesRegex(ValueError,"round 1 phase 0"): audit(self.src,self.bundle)

    def test_forged_schedule_and_duplicate_fields(self):
        self.report["steps"].extend(self.report["steps"][-2:])
        self.save()
        with self.assertRaisesRegex(ValueError,"unchanged round"): audit(self.src,self.bundle)
        (self.bundle/"witness.json").write_text('{"schema":2,"schema":1}')
        with self.assertRaisesRegex(ValueError,"duplicate"): audit(self.src,self.bundle)

    def test_wrong_skeleton_and_wrong_source(self):
        (self.bundle/"skeleton.pbm").write_bytes(b"P4\n1 1\n\x00")
        with self.assertRaisesRegex(ValueError,"saved skeleton"): audit(self.src,self.bundle)
        alternate = Path(self.temp.name)/"copy"
        alternate.write_bytes(self.src.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"source_file_sha256"): audit(alternate,self.bundle)
