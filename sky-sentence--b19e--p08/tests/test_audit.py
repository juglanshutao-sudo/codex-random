import io
import json
from functools import reduce
from itertools import permutations
from operator import xor
from pathlib import Path
import subprocess
import sys
import unittest

from nmea_wire import parse, WireError
from sky_sentence import audit

ROOT = Path(__file__).resolve().parents[1]


def sentence(body):
    return b"$" + body.encode() + b"*" + f"{reduce(xor,body.encode()):02X}".encode()


def events(*records, **options):
    return list(audit(io.BytesIO(b"\n".join(records)), **options))


def one(part=1, total=1, visible=1, sv=18, signal="1", talker="GP"):
    body = f"{talker}GSV,{total},{part},{visible},{sv},61,057,48"
    return sentence(body if signal is None else body + "," + signal)


class StreamAudit(unittest.TestCase):
    def test_trimble_as_published(self):
        sample = (ROOT / "examples/trimble-alloy.nmea").read_bytes().splitlines()
        reports = events(*sample, grouping="shared-pages")
        self.assertEqual((reports[0]["line"], reports[0]["detail"]), (8, "wire=11 computed=55"))
        self.assertEqual(reports[1]["missing"], [8])
        self.assertIsNone(reports[1]["snapshot"])
        self.assertEqual(sum(len(p["variants"][0]["observations"]) for p in reports[1]["pages"]), 22)
        audited = events(*sample)
        self.assertEqual({r["talker_scope"]: r["missing"] for r in audited if r["type"] == "episode"},
                         {"GP": [5,6,7,8], "GL": [1,2,3,4,8]})

    def test_corrected_counterfactual_shared_numbering(self):
        rows = (ROOT / "examples/trimble-alloy.nmea").read_bytes().splitlines()
        rows[-1] = rows[-1][:-2] + b"55"
        episode, summary = events(*rows, grouping="shared-pages")
        self.assertEqual(summary["complete"], 1)
        self.assertEqual(len(episode["snapshot"]), 25)
        self.assertEqual([e["sv"] for e in episode["snapshot"]][-3:], [111,112,114])
        self.assertEqual(episode["snapshot"][13]["talker"], "GL")

    def test_golden_interleaving_cli_save_and_reopen(self):
        result = subprocess.run([sys.executable, "sky_sentence.py", "--strict", "examples/interleaved.log"],
                                cwd=ROOT, capture_output=True, check=True)
        reports = list(map(json.loads, result.stdout.splitlines()))
        by_key = {(e["talker_scope"], e["signal"]): e for e in reports[:-1]}
        self.assertEqual(set(by_key), {("GP","1"), ("GP","5"), ("GL","1")})
        self.assertEqual(by_key["GP","1"]["pages"][2]["variants"][0]["lines"], [4,5])
        self.assertEqual([s["sv"] for s in by_key["GP","1"]["snapshot"]], [1,2,3])
        self.assertEqual(by_key["GP","1"]["snapshot"][0]["snr_db"], 0)
        self.assertIsNone(by_key["GL","1"]["snapshot"][0]["snr_db"])

    def test_shuffled_tail_is_order_invariant(self):
        for tail in permutations(range(2,6)):
            rows = [one(n, 5, 5, n) for n in (1, *tail)]
            ep, stats = events(*rows)
            self.assertEqual([r["sv"] for r in ep["snapshot"]], list(range(1,6)))
            self.assertEqual(stats["accepted"], 5)

    def test_duplicate_conflicts_preserve_both_wires(self):
        a, b = one(2,2,2,26), one(2,2,2,27)
        report, _ = events(one(1,2,2), a, a, b)
        self.assertIsNone(report["snapshot"])
        self.assertEqual(report["conflicts"], [2])
        self.assertEqual([v["lines"] for v in report["pages"][1]["variants"]], [[2,3], [4]])
        self.assertEqual([v["wire"].encode() for v in report["pages"][1]["variants"]], [a,b])

    def test_new_first_leaves_boundary_evidence(self):
        a = one(1,2,2)
        first, next_one, stats = events(a, a, one(2,2,2,20))
        self.assertEqual(first["missing"], [2])
        self.assertIn("same_first_payload", first["flags"])
        self.assertEqual(next_one["missing"], [])
        self.assertIn("uncertain_boundary", next_one["flags"])
        self.assertEqual(stats["ambiguous"], 2)

    def test_incompatible_header_marks_independent_new_scan(self):
        ep, next_one, summary = events(b"$GPGSV,2,1,02,01,12,100,45*4A",
                                       b"$GPGSV,1,1,01,22,44,144,41*4C")
        self.assertEqual((ep["status"], ep["missing"]), ("partial", [2]))
        self.assertEqual([row["sv"] for row in next_one["snapshot"]], [22])
        self.assertEqual((summary["partial"], summary["complete"]), (1, 1))

    def test_orphan_not_grafted_to_late_first(self):
        orphan, anchor, stats = events(one(2,2,2,21), one(1,2,2))
        self.assertEqual((orphan["missing"], anchor["missing"]), ([1],[2]))
        self.assertEqual(stats["ambiguous"], 2)

    def test_count_and_identity_integrity(self):
        for second, flag in [(one(2,2,2), "repeated_sv"), (one(1,1,2), "visible_count_mismatch")]:
            rows = [one(1,2,2), second] if flag == "repeated_sv" else [second]
            e, _ = events(*rows)
            self.assertIsNone(e["snapshot"])
            self.assertIn(flag, e["flags"])

    def test_absent_empty_hex_and_zero_signals_stay_separate(self):
        signals = [None, "", "0", "B"]
        reports = events(*(one(signal=s) for s in signals))
        self.assertEqual([e["signal"] for e in reports[:-1]], signals)

    def test_padding_and_sparse_observations(self):
        p = parse(sentence("GPGSV,1,1,01,03,,020,00,,,,,"))
        self.assertEqual(p.rows, ({"sv": 3, "elevation_deg": None, "azimuth_deg": 20, "snr_db": 0},))
        self.assertEqual(p.signal, "")
        no_sv, _ = events(sentence("GPGSV,1,1,00"))
        self.assertEqual(no_sv["snapshot"], [])

    def test_bad_fields_and_framing(self):
        for raw in [one()[:-3], one()[:-2] + b"XX", sentence("GPGSV,2,3,2"), sentence("GPGSV,1,1,1,1,90,360,0"),
                    sentence("GPGSV,1,1,1,,12,22,3"), sentence("GPGSV,1,1,1,12,34"), sentence("GPGSV,1,1,0,X")]:
            with self.subTest(raw=raw), self.assertRaises(WireError):
                parse(raw)
        diag, e, stats = events(b"x" * 2800, one())
        self.assertEqual((diag["code"], e["id"], stats["rejected"]), ("oversize", 2, 1))

    def test_line_and_exact_nanosecond_windows(self):
        a,b = one(1,2,2),one(2,2,2,20)
        e,f,_ = events(a,b"",b,max_lines=2)
        self.assertEqual((e["closed_by"], f["missing"]), ("line_window",[1]))
        e,_ = events(b"1731000000.000000001\t"+a,b"1731000000.000000002\t"+b,span_ns=1)
        self.assertEqual(e["status"], "complete")
        e,f,_ = events(b"1731000000.000000001\t"+a,b"1731000000.000000003\t"+b,span_ns=1)
        self.assertEqual(e["closed_by"], "receive_window")
        self.assertEqual(f["status"], "partial")

    def test_clock_discontinuities_and_changed_header(self):
        a,b = one(1,2,2),one(2,2,2,20)
        for lines, reason in [([b"2\t" + a, b"1\t" + b], "clock_regression"),
                              ([b"2\t" + a, b], "clock_mode_change"),
                              ([a, one(2,3,3,20)], "header_change")]:
            e, f, _ = events(*lines)
            self.assertEqual((e["closed_by"], f["missing"][0]), (reason, 1))

    def test_cli_strict_error_recovery(self):
        proc = subprocess.run([sys.executable, "sky_sentence.py", "--strict"], cwd=ROOT,
                              input=b"bad\n" + one(), capture_output=True)
        self.assertEqual(proc.returncode, 1)
        summary = json.loads(proc.stdout.splitlines()[-1])
        self.assertEqual((summary["rejected"], summary["complete"]), (1,1))


if __name__ == "__main__":
    unittest.main()
