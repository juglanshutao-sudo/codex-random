import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

import column

BASE = Path("data/metpy-example.txt").read_text().splitlines()
MIXED = Path("data/recover-launches.txt")

class InputTests(unittest.TestCase):
    def test_decimal_grammar(self):
        for start, end, field in [(9,15," 10_00"),(22,27,"  1_0"),(34,39,"  1_0"),
                                  (34,39,"  +10"),(34,39,"\t  10"),(34,39,"  10 ")]:
            r = column.parse_level(4, BASE[1][:start]+field+BASE[1][end:])
            self.assertIsNone(r["ratio"])
            self.assertTrue(any(x.endswith("_unreadable") for x in r["issues"]))

    def test_cli_reviewer_depression(self):
        proc = subprocess.run([sys.executable,"column.py","integrate","data/malformed-depression.txt",
                               "--station","ZZM00000001","--utc","2000-01-01T00","--bottom","1000",
                               "--top","900","--format","json"],capture_output=True,check=True)
        d = json.loads(proc.stdout)
        self.assertEqual(d["records"][0]["issues"],["depression_unreadable"])
        self.assertEqual((d["status"],d["covered_hpa"],d["column_pw_mm"]),("partial",50,None))

    def test_date_and_time(self):
        for field, bad in [("2000 01 01 00","1900 02 29 00"),("2000 01 01 00","2000 01 00 00"),
                           ("2000 01 01 00","2000 01 01 24"),("0000 ","2398 "),("0000 ","9900 "),
                           ("0000 ","24_0 "),("   3 "," 0_3 ")]:
            with self.assertRaisesRegex(ValueError, "line 42"):
                column.decode_header(42, BASE[0].replace(field,bad))
        for raw, precision in [("2359","minute"),("0099","hour"),("2399","hour"),("9999","unknown")]:
            h = column.decode_header(2, BASE[0][:27] + raw + BASE[0][31:])
            self.assertEqual(h["release_precision"],precision)

    def test_cli_recovery(self):
        args = [sys.executable,"column.py","list",str(MIXED)]
        strict = subprocess.run(args,capture_output=True)
        self.assertEqual(strict.returncode,2)
        self.assertIn(b"line 1",strict.stderr)
        recovered = subprocess.run(args+["--skip-invalid-launches"],capture_output=True,check=True)
        self.assertIn(b"line 1",recovered.stderr)
        self.assertIn(b"2000-02-29T99 3 5 nominal-hour-missing",recovered.stdout)
        h, r = list(column.soundings(io.StringIO(MIXED.read_text()),lambda _: None))[0]
        self.assertEqual(r[0][0],6)
        self.assertFalse(h["nominal_hour_known"])

    def test_wrong_record_counts_resume_at_next_header(self):
        for first in [BASE[:2], BASE+[BASE[-1]]]:
            errs = []
            blocks = list(column.soundings(io.StringIO("\n".join(first+BASE)),errs.append))
            self.assertEqual(len(blocks),1)
            self.assertEqual(blocks[0][0]["header_line"],len(first)+1)
            self.assertEqual(len(errs),1)
