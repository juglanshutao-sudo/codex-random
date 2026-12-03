"""Black-box checks against persisted reports; each invocation runs the public CLI."""
import csv
import hashlib
from fractions import Fraction
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "examples/raa.csv"


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def run_cli(self, as_of, tail="1", source=SOURCE, out="out", success=True, start=None):
        path = self.work / out
        extra = ["--backtest-from", str(start)] if start is not None else []
        result = subprocess.run([sys.executable, str(ROOT / "reserve.py"), str(source),
                                 "--as-of", str(as_of), "--tail", tail, "--out", str(path), *extra],
                                capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), json.loads((path/"summary.json").read_text()))
            return path
        self.assertEqual(result.returncode, 2, result.stderr)
        return result.stderr

    def sample(self, body):
        path = self.work/"sample.csv"
        path.write_text(body)
        return path

    def rows(self, directory, table):
        with (directory/f"{table}.csv").open() as stream:
            return list(csv.DictReader(stream))

    def test_public_benchmark_and_pair_provenance(self):
        out = self.run_cli(1990)
        summary = json.loads((out/"summary.json").read_text())
        self.assertEqual([summary["totals"][k] for k in ("latest","ultimate","outstanding")],
                         ["160987.00", "213122.23", "52135.23"])
        pairs = self.rows(out, "pairs")
        self.assertEqual(len(pairs),45)
        reversal = next(p for p in pairs if (p["origin"],p["from_age"])==("1982","6"))
        self.assertEqual(reversal["increment"],"-103.00")
        self.assertEqual(len(self.rows(out,"triangle")),100)
        self.assertTrue(all(p["status"] == "missing_actual" for p in self.rows(out,"holdout")))

    def test_full_diagonal_embargo(self):
        before = self.run_cli(1989)
        with SOURCE.open() as stream:
            cells = list(csv.reader(stream))
        for r in cells[1:]:
            j = 1990-int(r[0])+1
            r[j] = str(int(r[j])+123456)
        src = self.work/"altered.csv"
        with src.open("w") as stream:
            csv.writer(stream).writerows(cells)
        after = self.run_cli(1989, source=src, out="after")
        for table in ("factors","pairs","reserves","triangle"):
            self.assertEqual(self.rows(before,table), self.rows(after,table))
        old = self.rows(before,"holdout")
        new = self.rows(after,"holdout")
        self.assertEqual([r["predicted"] for r in old], [r["predicted"] for r in new])
        self.assertNotEqual([r["actual"] for r in old], [r["actual"] for r in new])
        self.assertEqual(old[0]["status"], "no_pairs")
        self.assertEqual(old[-1]["status"], "new_origin")
        self.assertEqual(sum(r["status"]=="scored" for r in old), 8)
        summary = json.loads((before/"summary.json").read_text())
        self.assertIsNone(summary["totals"]["ultimate"])
        self.assertEqual(summary["next_diagonal"]["mae"], "1754.50")

    def test_zero_denominator_propagation(self):
        out = self.run_cli(2021,source=self.sample("origin,1,2\n2020,0,6\n2021,10,\n"))
        factor, = self.rows(out,"factors")
        self.assertEqual([factor[k] for k in ("pairs","denominator","numerator","status")],
                         ["1","0.00","6.00","zero_denominator"])
        reserve = self.rows(out,"reserves")
        self.assertEqual(reserve[0]["ultimate"], "6.00")
        self.assertEqual(reserve[1]["ultimate"], "")
        self.assertIsNone(json.loads((out/"summary.json").read_text())["totals"]["outstanding"])

    def test_pair_sums_and_tail_hand_example(self):
        src = self.sample("origin,1,2\n2020,0,6\n2021,10,14\n2022,3,\n")
        out = self.run_cli(2022, "1.1", source=src)
        first, = self.rows(out,"factors")
        self.assertEqual((first["pairs"],first["factor"]),("2","2.0000000000"))
        latest = self.rows(out,"reserves")[-1]
        self.assertEqual((latest["ultimate"],latest["outstanding"]),("6.60","3.60"))

    def test_hidden_actual_can_be_blank(self):
        src = self.sample("origin,1,2,3\n2020,10,12,\n2021,5,,\n")
        out = self.run_cli(2021,source=src)
        holdout = self.rows(out,"holdout")
        self.assertEqual(holdout[1]["status"],"missing_actual")
        self.assertEqual(holdout[1]["predicted"],"6.00")

    def test_rejections_do_not_publish(self):
        for body, as_of, tail, reason in [
                ("origin,1,2,3\n2020,1,,3\n",2022,"1","origin 2020 age 2"),
                ("origin,1,3\n2020,1,3\n",2022,"1","header"),
                ("origin,1\n2020,-9\n",2022,"1","invalid amount"),
                ("origin,1\n2020,na\n",2022,"1","invalid amount"),
                ("origin,1\n2020,1\n2020,1\n",2022,"1","duplicate"),
                ("origin,1\n2020,91\n",2019,"1","no accident years"),
                ("origin,1\n2020,91\n",2020,"0","positive")]:
            with self.subTest(reason=reason):
                self.assertIn(reason,self.run_cli(as_of,tail,source=self.sample(body),success=False))
                self.assertFalse((self.work/"out").exists())

    def test_half_cent_reconciliation(self):
        source = ROOT/"examples/rounding.csv"
        for year in (2020, 2021):
            out = self.run_cli(year, "1.5", source=source, out=str(year))
            rows = self.rows(out,"reserves")
            summary = json.loads((out/"summary.json").read_text())
            totals = summary["totals"]
            for r in rows + [totals]:
                self.assertEqual(Fraction(r["ultimate"]) - Fraction(r["latest"]) - Fraction(r["outstanding"]),
                                 Fraction(r["display_adjustment"]))
                self.assertEqual(Fraction(r["ultimate_exact"]) - Fraction(r["latest"]),
                                 Fraction(r["outstanding_exact"]))
            self.assertEqual(rows[0]["display_adjustment"],"0.01")
            for column in ("ultimate","outstanding"):
                display_sum = sum(Fraction(r[column]) for r in rows)
                self.assertEqual(display_sum + Fraction(totals[column+"_row_sum_adjustment"]),
                                 Fraction(totals[column]))
            if year == 2021:
                self.assertEqual(totals["ultimate_row_sum_adjustment"],"-0.01")
                self.assertEqual(totals["outstanding_row_sum_adjustment"],"0.01")

    def test_source_identity_tracks_embargoed_data(self):
        original = self.sample("origin,1,2,3\n2020,10,12,15\n2021,5,7,9\n")
        before = self.run_cli(2020, source=original)
        h1 = json.loads((before/"summary.json").read_text())["source_sha256"]
        self.assertEqual(h1, hashlib.sha256(original.read_bytes()).hexdigest())
        original.write_text(original.read_text().replace(",15",",16"))
        after = self.run_cli(2020, source=original, out="after")
        h2 = json.loads((after/"summary.json").read_text())["source_sha256"]
        self.assertNotEqual(h1, h2)
        for p in before.glob("*.csv"):
            self.assertEqual(p.read_bytes(),(after/p.name).read_bytes())

    def test_rolling_raw_oracle_and_open_end(self):
        raa = self.run_cli(1989, start=1981)
        oracle = subprocess.run([sys.executable, str(ROOT/"research/check_vintages.py"), str(raa)],
                                capture_output=True, text=True)
        self.assertEqual(oracle.returncode, 0, oracle.stderr)
        opened = self.run_cli(1990, start=1989, out="open")
        vintages = self.rows(opened,"vintages")
        self.assertEqual((vintages[-1]["missing_actual"], vintages[-1]["coverage_pct"],
                          vintages[-1]["mae"]), ("9","",""))
        self.assertEqual(vintages[0]["mae"],"1754.50")
        self.assertIn("backtest-from", self.run_cli(1989,start=1990,out="invalid",success=False))
        self.assertFalse((self.work/"invalid").exists())

    def test_each_vintage_fits_only_observations_then_available(self):
        def read_run(out, table, year):
            return [r for r in self.rows(out,table) if r["as_of"]==str(year)]
        body = "origin,1,2,3\n2020,20,40,50\n2021,10,30,40\n2022,12,17,20\n2023,20,22,\n"
        base = self.run_cli(2022,start=2020,source=self.sample(body))
        changed = self.run_cli(2022,start=2020,source=self.sample(body.replace(",40,50",",40,60")),
                               out="changed")
        for year in (2020,2021):
            self.assertEqual(read_run(base,"vintage_factors",year), read_run(changed,"vintage_factors",year))
            before = read_run(base,"vintage_holdouts",year)
            after = read_run(changed,"vintage_holdouts",year)
            self.assertEqual([r["predicted"] for r in before],[r["predicted"] for r in after])
        self.assertNotEqual(read_run(base,"vintage_factors",2022), read_run(changed,"vintage_factors",2022))
        self.assertNotEqual(read_run(base,"vintage_holdouts",2021), read_run(changed,"vintage_holdouts",2021))

    def test_output_preserved_on_retry(self):
        first = self.run_cli(1990)
        snapshot = {p.name:p.read_bytes() for p in first.iterdir()}
        self.assertIn("already exists",self.run_cli(1989,success=False))
        self.assertEqual(snapshot,{p.name:p.read_bytes() for p in first.iterdir()})


if __name__ == "__main__":
    unittest.main(verbosity=2)
