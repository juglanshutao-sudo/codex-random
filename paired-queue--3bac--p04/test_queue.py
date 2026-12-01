import csv
from collections import deque
import heapq
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import random
import tempfile
import unittest

import numpy as np
from inference import summarize
from model import Condition, replicate, waits, workload
from paired_queue import load_design, replay, study

ROOT = Path(__file__).parent
CASE = Condition("test", 7, 32, 2, 3, 2, "exponential")


def event_waits(arrivals, work, capacity):
    events = [(time, 1, i) for i, time in enumerate(arrivals)]
    heapq.heapify(events)
    line = deque()
    busy = 0
    results = [None] * len(work)
    while events:
        time, arrival, index = heapq.heappop(events)
        if arrival:
            line.append(index)
        else:
            busy -= 1
        if line and busy < capacity:
            job = line.popleft()
            busy += 1
            results[job] = time - arrivals[job]
            heapq.heappush(events, (time + work[job], 0, job))
    return results


class QueueTests(unittest.TestCase):
    def test_independent_events_with_ties(self):
        rng = random.Random(44)
        for _ in range(200):
            n = rng.randint(1, 40)
            arrivals = sorted(rng.randrange(20) for _ in range(n))
            work = [rng.randrange(9) for _ in range(n)]
            servers = rng.randint(1, 8)
            self.assertEqual(waits(arrivals, work, servers), event_waits(arrivals, work, servers))

    def test_streams_replay(self):
        for i in range(5):
            values = replicate(CASE, 101, i)
            self.assertGreaterEqual(values[0], values[1])
            for arm, cols in (("common", [0, 1]), ("independent-a", [2]), ("independent-b", [3])):
                with redirect_stdout(io.StringIO()) as buf:
                    replay(CASE, 101, i, arm)
                rows = list(csv.reader(io.StringIO(buf.getvalue())))[1:]
                for j, col in enumerate(cols):
                    self.assertAlmostEqual(np.mean([float(r[3+j]) for r in rows]), values[col])

    def test_stream_identity_and_prefix(self):
        short = Condition("test", 7, 16, 2, 3, 2, "exponential")
        full = workload(CASE, 101, 0, 0)
        for a, b in zip(full, workload(short, 101, 0, 0), strict=True):
            np.testing.assert_array_equal(a[:16], b)
        self.assertFalse(np.array_equal(full[1], workload(CASE, 101, 0, 1)[1]))
        self.assertFalse(np.array_equal(full[1], workload(CASE, 101, 1, 0)[1]))

    def test_covariance_and_degenerate(self):
        rows = [replicate(CASE, 22, i) for i in range(30)]
        result = summarize(rows, CASE.id, 199)["common"]
        a, b, _, _ = np.array(rows).T
        self.assertAlmostEqual(result["variance"], a.var(ddof=1) + b.var(ddof=1) - 2 * result["covariance_ab"])
        result = summarize([(0, 0, 0, 0)] * 6, 1, 199)
        self.assertIsNone(result["variance_ratio"])
        self.assertIsNone(result["ratio_ci95"])
        self.assertIsNone(result["common"]["mean_ci95"])

    def test_design_rejections(self):
        sample = json.loads((ROOT / "examples/quick.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for bad in (dict(sample, seeds=[1, 1]), dict(sample, replications=True),
                        dict(sample, bootstrap=4), dict(sample, conditions=sample["conditions"] * 2)):
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    load_design(path)
            for rate in (0, float("nan"), -0.4):
                with self.assertRaises(ValueError):
                    Condition("test", 1, 2, 1, 2, rate, "exponential")

    def test_end_to_end_and_overwrite(self):
        design, cases = load_design(ROOT / "examples/quick.json")
        design["replications"] = 6
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "experiment"
            study(design, cases, output)
            with (output / "raw.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 6)
            self.assertAlmostEqual(float(rows[2]["common_a"]), replicate(cases[0], 701, 2)[0])
            with self.assertRaises(ValueError):
                study(design, cases, output)


if __name__ == "__main__":
    unittest.main()
