import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from samledger import audit, parse_cigar, AuditError

ROOT = Path(__file__).resolve().parent

def row(cigar, seq="*", pos=1, flag=0, ref="tile", qual="*"):
    return f"fixture\t{flag}\t{ref}\t{pos}\t0\t{cigar}\t*\t0\t0\t{seq}\t{qual}\n"


class Coordinates(unittest.TestCase):
    def test_hand_drawn(self):
        report = audit((ROOT/"examples/toy.sam").read_text().splitlines())
        self.assertEqual(report["coverage"], {
            "tileA": [[0,1,1],[1,2,2],[2,6,1],[7,8,1]], "tileB": [[9,10,1]]})
        self.assertEqual(report["counts"], dict(included=3, filtered=1, unmapped=1, unavailable=0, invalid=0))
        self.assertEqual(report["records"][0]["query_consumed"], 7)
        self.assertEqual(report["records"][0]["reference_consumed"], 8)

    def test_clips_and_padding(self):
        self.assertEqual(parse_cigar("1H1S2M1I1P2X1S1H", 3), (7,7,[(3,7)]))
        for invalid in ["1M1S1M","1M2H2M","1Z","1Mgarbage","5","", "1M-1D"]:
            with self.subTest(invalid=invalid), self.assertRaises(AuditError):
                parse_cigar(invalid, 0)

    def test_flags_and_unknown_coordinates(self):
        flags = [0,4,16,256,512,1024,2048]
        fixture = [row("1M", flag=f) for f in flags] + [row("*"),row("1M", pos=0)]
        self.assertEqual(audit(fixture)["coverage"], {"tile":[[0,1,3]]})
        report = audit(fixture, 0)
        self.assertEqual(report["coverage"], {"tile":[[0,1,6]]})
        self.assertEqual(report["counts"]["unavailable"], 2)

    def test_clean_and_malformed_process(self):
        for name, code in [("toy", 0), ("errors", 1)]:
            proc = subprocess.run([sys.executable, "-B", str(ROOT/"samledger.py"), "-"],
                                  input=(ROOT/f"examples/{name}.sam").read_text(), capture_output=True, text=True)
            self.assertEqual(proc.returncode, code)
            report = json.loads(proc.stdout)
            if code:
                self.assertEqual([d["line"] for d in report["diagnostics"]], [2,3,4,5])
                self.assertEqual(report["coverage"], {"tileA":[[11,12,1]]})

    def test_empty_interval_and_ring(self):
        report = audit(io.StringIO("@SQ\tSN:tile\tLN:4\tTP:circular\n"+row("10M",pos=4)+row("2I",pos=4)))
        self.assertEqual(report["coverage"], {"tile":[[0,1,3],[1,3,2],[3,4,3]]})
        self.assertEqual(report["records"][1]["reference_consumed"], 0)

    def test_known_fields_of_partial_records(self):
        items = ["@SQ\tSN:tile\tLN:5", row("*", pos=6),
                 row("1?", pos=0), row("3M", seq="N", pos=0),
                 row("2I",seq="NN",pos=0), row("*",pos=5)]
        report = audit(items)
        self.assertEqual([d["code"] for d in report["diagnostics"]],
                         ["out_of_bounds","bad_cigar","query_length"])
        self.assertEqual(report["counts"]["unavailable"], 2)
        self.assertEqual(report["coverage"], {"tile":[]})

    def test_compact_counts_errors_and_depth(self):
        fixture = [row("1M",pos=2), row("2M")] + ["broken"]*73
        full = audit(fixture)
        compact = audit(iter(fixture), compact=True)
        self.assertIsNone(compact["records"])
        self.assertEqual(compact["coverage"], full["coverage"])
        self.assertEqual(compact["counts"], full["counts"])
        self.assertEqual(compact["diagnostic_counts"], {"short_record":73})
        self.assertEqual(compact["diagnostics"], full["diagnostics"][:50])
        self.assertEqual(compact["reference_summary"]["tile"],
                         dict(covered_bases=2, aligned_bases=3, max_depth=2))

    def test_late_header_and_partial_records(self):
        r = audit([row("2M", seq="N"), "@SQ\tSN:bad\tLN:20", "short", row("2N1M")])
        self.assertEqual([d["code"] for d in r["diagnostics"]], ["query_length","late_header","short_record"])
        self.assertEqual(r["coverage"], {"tile":[[2,3,1]]})


if __name__ == "__main__":
    unittest.main()
