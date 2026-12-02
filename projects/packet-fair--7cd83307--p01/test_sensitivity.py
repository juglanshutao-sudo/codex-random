from pathlib import Path
import unittest

from clocklab import read_packets, schedule, summarize
from experiment import paired
from sensitivity import sweep_seed


class QuantumSweepTests(unittest.TestCase):
    def test_pairing_and_baseline_identity(self):
        rows = list(sweep_seed(4))
        for field in ("burst_sha256", "mixed_sha256", "rr_p95_wait", "rr_error_4500",
                      "rr_error_96000"):
            self.assertEqual(len({r[field] for r in rows}), 1)
        row = next(r for r in rows if r["quantum"] == 1500)
        registered = paired(4, "bursts")
        self.assertEqual(row["burst_sha256"], registered["offered_sha256"])
        self.assertEqual(row["delta_p95_wait"], registered["burst_delta"])

    def test_wait_reversal_witness(self):
        packets = read_packets(Path(__file__).parent / "examples/latency-reversal.csv")
        for policy, expected in (("rr", 299), ("drr", 2999)):
            observed = summarize(schedule(packets, policy, 1500), 6000)["flows"]["C"]
            self.assertEqual(observed["p95_queue_wait"], expected)
            self.assertEqual(observed["service_bytes"], 100)
