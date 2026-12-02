"""Independent small-profile oracle, exporter replay and command-line regression checks."""
import csv
import hashlib
import io
import itertools
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ridgeledger import METRICS, NS, audit
from swings import trace_swings


def best_variation(values, threshold):
    """Enumerate every time-ordered subset and score every admissible journey."""
    best = 0
    for size in range(2, len(values) + 1):
        for path in itertools.combinations(values, size):
            lengths = [abs(b - a) for a, b in zip(path, path[1:])]
            if min(lengths) >= threshold:
                best = max(best, sum(lengths))
    return best


def cmd(*args):
    return subprocess.run([sys.executable, str(ROOT / "ridgeledger.py"), *map(str, args)],
                          text=True, capture_output=True, check=False)


class AuditTests(unittest.TestCase):
    def test_exhaustive_qualified_oracle_and_endpoint_conservation(self):
        for levels in itertools.product(range(4), repeat=5):
            for t in (0, 1, 2, 3):
                points = list(enumerate(levels, 1))
                turns = trace_swings(points, t)
                self.assertEqual(sum(abs(k["delta_m"]) for k in turns), best_variation(levels, t), (levels, t))
                included = trace_swings(points, t, "include")
                self.assertEqual(sum(k["delta_m"] for k in included), levels[-1] - levels[0])
                for leg in turns:
                    self.assertLess(leg["from_point"], leg["to_point"])
                    self.assertGreaterEqual(leg["decision_point"], leg["to_point"])
                    self.assertEqual(leg["delta_m"], levels[leg["to_point"]-1] - levels[leg["from_point"]-1])
                    self.assertGreaterEqual(abs(leg["delta_m"]), t)

    def test_flat_peak_first_point_and_exact_threshold(self):
        rows = trace_swings(list(enumerate([4, 7, 7, 4], 1)), 3)
        self.assertEqual([(r["from_point"], r["to_point"]) for r in rows], [(1, 2), (2, 4)])

    def test_hand_worked_segment_boundaries(self):
        report = audit((ROOT / "samples/broken-ridge.gpx").read_bytes(), Decimal(5), "qualified")
        self.assertEqual((report["track_count"], report["segment_count"]), (2, 4))
        s = report["summary"]
        self.assertEqual(tuple(s[k] for k in METRICS), (19, 13, 14, 8))
        self.assertEqual((s["missing_points"], s["invalid_points"], s["comparable_pairs"]), (2, 1, 11))
        self.assertEqual(report["segments"][0]["gaps"], [{"from_point":11, "to_point":11, "reason":"missing"}])
        self.assertIsNone(report["segments"][1]["raw_gain_m"])
        self.assertIsNone(report["segments"][2]["filtered_loss_m"])
        self.assertEqual(report["segments"][3]["runs"][0]["turns"][0]["from_point"], 1)

    def test_csv_and_json_public_track_independent_replay(self):
        gpx = ROOT / "samples/puhoi-track.gpx"
        raw = gpx.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "8bd7caf483be633dbad18dda424ae91ca3facd88bbd8abd5dea321fd23302ed9")
        original = ET.fromstring(raw)
        levels = [Decimal(p.text) for p in original.findall(f"{NS}trk/{NS}trkseg/{NS}trkpt/{NS}ele")]
        self.assertEqual(len(levels), 495)
        args = (gpx, "--threshold", "5", "--format")
        result = cmd(*args, "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        csv_result = cmd(*args, "csv")
        self.assertEqual(csv_result.returncode, 0, csv_result.stderr)
        rows = list(csv.DictReader(io.StringIO(csv_result.stdout)))
        self.assertEqual([r["row"] for r in rows[:3]], ["total", "segment", "run"])
        deltas = []
        for turn in rows[3:]:
            self.assertEqual(turn["row"], "turn")
            a, b = int(turn["from_point"])-1, int(turn["to_point"])-1
            delta = levels[b] - levels[a]
            self.assertEqual(delta, Decimal(turn["delta_m"]))
            deltas.append(delta)
        self.assertEqual(len(deltas), 13)
        raw_steps = [y-x for x, y in zip(levels, levels[1:])]
        expected = [sum(d for d in seq if d>0) for seq in (raw_steps, [-d for d in raw_steps], deltas, [-d for d in deltas])]
        for key, value in zip(METRICS, expected):
            self.assertEqual(Decimal(report["summary"][key]), value)
            self.assertEqual(Decimal(rows[0][key]), value)

    def test_decimal_comparison_at_boundary(self):
        values = [Decimal(s) for s in ("1.1", "1.4", "1.1")]
        self.assertEqual([r["delta_m"] for r in trace_swings(list(enumerate(values, 1)), Decimal(".3"))],
                         [Decimal(".3"), Decimal("-.3")])

    def test_unknown_coverage_and_foreign_elevation(self):
        source = f'''<gpx xmlns="{NS[1:-1]}" xmlns:e="urn:example" version="1.1"><trk><trkseg>
          <trkpt lat="0" lon="0"><e:ele>128</e:ele></trkpt>
          <trkpt lat="0" lon="0"><ele>1</ele><ele>2</ele></trkpt>
          <trkpt lat="0" lon="0"><ele> </ele></trkpt>
          <trkpt lat="0" lon="0"><ele>5</ele></trkpt>
        </trkseg></trk></gpx>'''.encode()
        s = audit(source, Decimal(0), "include")["summary"]
        self.assertEqual((s["usable_points"], s["missing_points"], s["invalid_points"]), (1, 1, 2))
        self.assertEqual(s["comparable_pairs"], 0)
        self.assertTrue(all(s[k] is None for k in METRICS))

    def test_hand_attribution_and_unavailable(self):
        raw = (ROOT / "samples/broken-ridge.gpx").read_bytes()
        report = audit(raw, Decimal(5), "qualified", [0, 5, 8])
        loose, equal, strict = report["comparisons"]
        marks = [(s["from_point"], s["to_point"], s["gain_change_m"], s["loss_change_m"])
                 for s in loose["changed_spans"]]
        self.assertCountEqual(marks, [(1, 2, 0, 2), (2, 6, 2, 2), (6, 9, 1, 1), (9, 10, 2, 0)])
        self.assertEqual(equal["changed_spans"], [])
        self.assertEqual(len(strict["changed_spans"]), 1)
        span = strict["changed_spans"][0]
        self.assertEqual(tuple(span[k] for k in ("track", "segment", "run", "from_point", "to_point",
                                                   "gain_change_m", "loss_change_m")), (2, 1, 1, 1, 2, -5, 0))
        only_gap = f'<gpx xmlns="{NS[1:-1]}" version="1.1"><trk><trkseg/></trk></gpx>'.encode()
        item = audit(only_gap, 5, "include", [10])["comparisons"][0]
        self.assertIsNone(item["gain_change_m"])
        self.assertEqual(item["changed_spans"], [])

    def test_public_comparison_reconciles_to_separate_ledgers(self):
        gpx = ROOT / "samples/puhoi-track.gpx"
        for policy in ("include", "qualified"):
            args = (gpx, "--endpoints", policy, "--compare", "0", "2", "5", "10", "20", "2")
            compared = cmd(*args, "--format", "json")
            self.assertEqual(compared.returncode, 0, compared.stderr)
            items = json.loads(compared.stdout)["comparisons"]
            self.assertEqual([i["threshold_m"] for i in items], ["0", "2", "5", "10", "20"])
            exported = cmd(*args, "--format", "csv")
            self.assertEqual(exported.returncode, 0, exported.stderr)
            csv_rows = list(csv.DictReader(io.StringIO(exported.stdout)))
            for item in items:
                threshold = item["threshold_m"]
                result = cmd(gpx, "--threshold", threshold, "--endpoints", policy, "--format", "json")
                self.assertEqual(result.returncode, 0, result.stderr)
                ledger = json.loads(result.stdout)["summary"]
                for key in ("gain", "loss"):
                    delta = key + "_change_m"
                    self.assertEqual(item[key + "_m"], ledger["filtered_" + key + "_m"])
                    self.assertEqual(sum(Decimal(span[delta]) for span in item["changed_spans"]), Decimal(item[delta]))
                    self.assertEqual(sum(Decimal(r[delta]) for r in csv_rows if r["row"] == "span"
                                         and r["threshold_m"] == threshold), Decimal(item[delta]))

    def test_xml_encoding_failure_and_recovery(self):
        body = (ROOT / "samples/broken-ridge.gpx").read_bytes().split(b"?>", 1)[1]
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "encoding.gpx"
            for encoding in ("unknown-codepage", "shift_jis", "utf-16"):
                with self.subTest(encoding=encoding):
                    source.write_bytes(f'<?xml version="1.0" encoding="{encoding}"?>'.encode() + body)
                    result = cmd(source)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("encoding", result.stderr.lower())
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.stdout, "")
            source.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>' + body)
            self.assertEqual(cmd(source).returncode, 0)

    def test_errors_and_recovery(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.gpx"
            for data in (b"unclosed <", b'<gpx version="1.1"/>',
                         f'<gpx version="1.1" xmlns="{NS[1:-1]}"><rte/></gpx>'.encode()):
                p.write_bytes(data)
                result = cmd(p)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)
            p.write_bytes((ROOT / "samples/broken-ridge.gpx").read_bytes())
            for invalid in ("-1", "NaN", "1e99"):
                self.assertEqual(cmd(p, "--threshold", invalid).returncode, 2)
            self.assertEqual(cmd(p, "--threshold", ".25").returncode, 0)


if __name__ == "__main__":
    unittest.main()
