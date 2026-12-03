import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from rating_reach import D, Review, dump, timestamp

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "examples/logan"
BENCH = ROOT / "examples/bench"


class ReviewCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        shutil.copytree(BENCH, self.work, dirs_exist_ok=True)
        self.plans = self.work / "periods.json"
        self.visits = self.work / "visits.csv"

    def run_plan(self):
        return Review(self.plans, self.visits)

    def alter(self, function):
        data = json.loads(self.plans.read_bytes())
        function(data)
        self.plans.write_text(dump(data))

    def cli(self, *args):
        return subprocess.run([sys.executable, ROOT/"rating_reach.py", *args],
                              capture_output=True,text=True)

    def test_real_visits_have_independent_published_answers(self):
        reported = Review(LOG/"expanded.json",LOG/"visits.csv")
        computed = Review(LOG/"base.json",LOG/"visits.csv")
        for a,b,expected in zip(reported.rows,computed.rows,["67.4","64.23","98.4"],strict=True):
            self.assertEqual(a["predicted_cfs"],expected)
            self.assertLessEqual(abs(D(b["predicted_cfs"])-D(expected)),D(".005"))
        self.assertEqual(reported.rows[1]["residual_cfs"],"2.57")
        self.assertEqual(reported.rows[1]["trace"]["lookup_stage_ft"],"2.41")
        self.assertEqual(reported.rows[1]["trace"]["shift_in_table_ft"],"-0.1")
        self.assertNotIn("hydraulic_shift_applied_ft",reported.rows[1]["trace"])

    def test_real_raw_water_level_and_hydraulic_shifts(self):
        row = Review(LOG/"sensor.json", LOG/"simulated-sensor.csv").rows[0]
        self.assertEqual([row["trace"][x] for x in ("stage_correction_ft","gage_height_ft",
            "hydraulic_shift_applied_ft","lookup_stage_ft")],["-0.02","2.6","-0.1","2.5"])
        self.assertAlmostEqual(float(row["predicted_cfs"]),98.40097671684,places=8)

    def test_date_boundary_and_residual_sign_by_hand(self):
        before,after,zero,*rest=self.run_plan().rows
        self.assertEqual((before["period"],before["predicted_cfs"],before["residual_cfs"]),("before","11","1"))
        self.assertEqual((after["period"],after["predicted_cfs"],after["residual_cfs"]),("after","14","-2"))
        self.assertEqual(after["trace"]["rating_segment"]["weight"],"0.5")
        self.assertIsNone(zero["residual_pct"])
        self.assertEqual(zero["trace"]["rating_segment"]["rows"],[5,5])
        self.assertEqual(zero["percent_status"],"ZERO_MEASURED")
        self.assertEqual([r["reason"] for r in rest],["CORRECTION_OUT_OF_RANGE","STATION_MISMATCH","NO_PERIOD"])

    def test_rejects_ambiguous_or_reversed_windows(self):
        self.alter(lambda c:c["periods"][1].update(start="2020-01-15T00:00:00Z"))
        with self.assertRaisesRegex(ValueError,"冲突"): self.run_plan()
        self.alter(lambda c:c["periods"][0].update(end="2019-01-01T00:00:00Z"))
        with self.assertRaisesRegex(ValueError,"晚于"): self.run_plan()

    def test_base_and_exsa_role_validation(self):
        shutil.copytree(LOG,self.work,dirs_exist_ok=True)
        self.plans=self.work/"expanded.json"
        self.alter(lambda c:c["periods"][0].update(rating_shift="0"))
        with self.assertRaisesRegex(ValueError,"已含"): self.run_plan()
        self.plans=self.work/"base.json"
        self.alter(lambda c:c["periods"][0].update(method="expanded_base"))
        with self.assertRaisesRegex(ValueError,"稀疏"): self.run_plan()

    def test_cannot_swap_files_or_cross_station(self):
        self.alter(lambda c:c["periods"][0].update(stage_correction="base.rdb"))
        with self.assertRaises(ValueError): self.run_plan()
        p=self.work/"base.rdb"
        p.write_text(p.read_text().replace("99999999","99999998"))
        with self.assertRaisesRegex(ValueError,"站号"): self.run_plan()

    def test_mismatched_version_and_corrupted_correction(self):
        f=self.work/"corr-A.rdb"
        original=f.read_text()
        f.write_text(original.replace('ID="bench"','ID="invalid"'))
        with self.assertRaisesRegex(ValueError,"版本"): self.run_plan()
        f.write_text(original.replace("1.02\t0.00\t1.02","1.02\t0.00\t1.03"))
        with self.assertRaisesRegex(ValueError,"CORRINDEP"): self.run_plan()

    def test_per_measurement_reasons_do_not_abort_batch(self):
        review=self.run_plan()
        template=review.rows[0]["input"]
        for update,reason in [({"basis":"gage_height"},"STAGE_BASIS_MISMATCH"),({"time":"2020-01-29"},"INVALID_TIME"),
                              ({"stage_ft":"nan"},"INVALID_NUMBER"),({"source":" "},"MISSING_SOURCE"),
                              ({"measured_cfs":"-1"},"NEGATIVE_DISCHARGE")]:
            self.assertEqual(review.assess(dict(template,**update))["reason"],reason)
        for bad in ("2020-02-01T02:21:00+01:79","2020-02-31T00:00:00Z"):
            with self.assertRaises(ValueError): timestamp(bad)

    def test_no_extrapolation_after_applying_shifts(self):
        self.alter(lambda c:c["periods"][1].update(rating_shift="0.005"))
        row=self.run_plan().rows[2]
        self.assertEqual((row["reason"],row["trace"]["lookup_stage_ft"]),("RATING_OUT_OF_RANGE","1.045"))
        self.alter(lambda c:c["periods"][1].update(rating_shift=[["1.00","0"],["1.01","0"]]))
        self.assertEqual(self.run_plan().rows[1]["reason"],"SHIFT_OUT_OF_RANGE")

    def test_hydraulic_shift_interpolates_at_gage_height(self):
        self.alter(lambda c:c["periods"][1].update(rating_shift=[["1.01","0"],["1.02","0.01"]]))
        row=self.run_plan().rows[1]
        self.assertEqual(row["trace"]["hydraulic_shift_applied_ft"],"0.005")
        self.assertEqual(row["predicted_cfs"],"16")

    def test_refuses_missing_or_unsorted_points(self):
        f=self.work/"base.rdb"
        s=f.read_text()
        for changed in (s.replace("1.02\t16\t\n",""),s.replace("1.02\t16","1.01\t16")):
            f.write_text(changed)
            with self.assertRaises(ValueError):self.run_plan()

    def test_output_reopen_tamper_detection_and_failed_write(self):
        out, flat=self.work/"ledger.json", self.work/"flat.csv"
        self.assertEqual(self.cli("run",self.plans,self.visits,out).returncode,0)
        self.assertEqual(self.cli("verify",self.plans,self.visits,out).returncode,0)
        self.assertEqual(self.cli("csv",out,flat).returncode,0)
        with flat.open() as f: exported=list(csv.DictReader(f))
        self.assertEqual(exported[1]["residual_cfs"],"-2")
        self.assertEqual(exported[3]["predicted_cfs"],"")
        saved=out.read_bytes()
        self.alter(lambda c:c["periods"][0].update(source="另一份说明"))
        self.assertEqual(self.cli("verify",self.plans,self.visits,out).returncode,2)
        protected=self.visits.read_bytes()
        self.assertEqual(self.cli("run",self.plans,self.visits,self.visits).returncode,2)
        self.assertEqual(self.visits.read_bytes(),protected)
        self.visits.write_text("invalid\n")
        self.assertEqual(self.cli("run",self.plans,self.visits,out).returncode,2)
        self.assertEqual(out.read_bytes(),saved)

    def test_reextract_public_measurements(self):
        result=subprocess.check_output([sys.executable,LOG/"extract_visits.py"])
        self.assertEqual(result,(LOG/"visits.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
