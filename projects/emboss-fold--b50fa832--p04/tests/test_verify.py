import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT/"examples/workbook.pef"


class VerifyJobs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.job = Path(self.tmp.name)/"job"

    def command(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"embossfold.py"), *map(str,args)],
                              capture_output=True, text=True)

    def pack(self):
        result = self.command("pack", SAMPLE, "--sheets-per-volume","3","--out",self.job)
        self.assertEqual(result.returncode,0,result.stderr)

    def verify(self, *args):
        return self.command("verify", self.job, SAMPLE, *args)

    def test_checks_cut_capacity_and_original_reprint_intent(self):
        self.pack()
        good = self.verify("--sheets-per-volume","3")
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn("[2, 3]", good.stdout)
        self.assertIn("3 sheet(s) changed", good.stdout)
        for budget, message in [("2","exceeds 2-sheet"), ("5","previous volume had room")]:
            res = self.verify("--sheets-per-volume",budget)
            self.assertEqual(res.returncode,2)
            self.assertIn(message,res.stderr)
        repair = self.job.parent/"repair"
        args = ["--sheet","1:4","--sheet","1:2","--sheet","2:1"]
        self.assertEqual(self.command("replace", SAMPLE, *args, "--out",repair).returncode,0)
        self.assertEqual(self.command("verify",repair,SAMPLE,*args).returncode,0)
        wrong = self.command("verify",repair,SAMPLE,"--sheet","1:1","--sheet","1:2","--sheet","2:1")
        self.assertEqual(wrong.returncode,2)
        self.assertIn("source v1/sheet1",wrong.stderr)

    def test_detects_tactile_row_and_rowgap_edits_without_trusting_csv(self):
        self.pack()
        book = self.job/"book.pef"
        original = book.read_text()
        for old, new, text in [('⠁⠃⠀','⠁⠃','sheet1'),
                               ('rowgap="2">⠀⠉','rowgap="3">⠀⠉','verso')]:
            book.write_text(original.replace(old,new))
            res = self.verify("--sheets-per-volume","3")
            self.assertEqual(res.returncode,2)
            self.assertIn(text,res.stderr)
            self.assertIn("effective row gaps differ",res.stderr)

    def test_detects_changed_sheet_ledger_and_partial_receipt(self):
        self.pack()
        csv_path = self.job/"sheets.csv"
        with csv_path.open(newline="") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames
            original = list(reader)
        for field, value in [('recto_sha256','0'*64),('source_section','88'),('verso_state','simplex')]:
            rows = [dict(row) for row in original]
            rows[0][field] = value
            with csv_path.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=headers)
                writer.writeheader()
                writer.writerows(rows)
            res=self.verify("--sheets-per-volume","3")
            self.assertEqual(res.returncode,2)
            self.assertIn(f"ledger {field}",res.stderr)
        rows = csv_path.read_text().splitlines()
        csv_path.write_text("\n".join(rows[:-1])+"\n")
        # Repair the first mutated field so the missing final line is observable.
        csv_path.write_text(csv_path.read_text().replace(",simplex,2,",",source-page,2,"))
        res = self.verify("--sheets-per-volume","3")
        self.assertEqual(res.returncode,2)
        self.assertIn("row count differs",res.stderr)

    def test_explicit_empty_page_is_distinct_from_an_implicit_back(self):
        self.pack()
        book=self.job/"book.pef"
        text=book.read_text().replace("<page><row>⠉</row></page>","<page><row>⠉</row></page><page/>")
        book.write_text(text)
        res=self.verify("--sheets-per-volume","3")
        self.assertEqual(res.returncode,2)
        self.assertIn("implicit blank mismatch",res.stderr)
