import csv
import tempfile
import unittest
from pathlib import Path

import rim_account as ledger

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Coverage(unittest.TestCase):
    def test_each_context_against_table6_and_population(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "result"
            ledger.report(ROOT / "examples/west_mersea.csv", out, ("context",))
            target = read(ROOT / "examples/table6_targets.csv")
            groups = read(out / "groups.csv")
            self.assertEqual([{k: r[k] for k in target[0]} for r in groups], target)
            buckets = read(out / "coverage.csv")
            f22 = [r for r in buckets if r["context"] == "F22"]
            self.assertEqual([(r["rim_status"], r["sherds"], r["weight_g"],
                               r["group_weight_pct"], r["measured_eve"]) for r in f22],
                             [("measured","1","1","50.0000","0.02"),
                              ("unrecorded","1","1","50.0000","")])
            f07, = [r for r in buckets if r["context"] == "F07"]
            self.assertEqual((f07["weight_g"], f07["site_weight_pct"], f07["batches"]),
                             ("18","42.8571","2"))
            self.assertEqual(sum(int(r["sherds"]) for r in buckets), 16)

    def test_exact_source_span_with_blank_and_multiline_record(self):
        data = ('batch_id,context,fabric,form,sherds,weight_g,rim_status,rim_pct,source\n'
                '\nA,S,F,J,1,2,unrecorded,,"甲\n乙"\n\nB,S,F,J,1,1,no_rim,,丙\n')
        with tempfile.TemporaryDirectory() as folder:
            inp = Path(folder) / "notes.csv"
            inp.write_text(data, encoding="utf-8")
            out = Path(folder) / "out"
            ledger.report(inp, out, ("context",))
            self.assertEqual([(r["input_line_start"], r["input_line"], r["source"])
                              for r in read(out / "records.csv")],
                             [("3","4","甲\n乙"), ("6","6","丙")])
