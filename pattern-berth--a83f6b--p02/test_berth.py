import itertools
import unittest

try:
    import packing
except ModuleNotFoundError:
    packing = None


class CoreTests(unittest.TestCase):
    def test_matched_and_stranded_reservations(self):
        self.assertIsNotNone(packing, "an online allocator is required")
        for stream, costs in [([4, 4, 6, 6], (3, 2)), ([4, 4, 4, 4], (2, 4))]:
            with self.subTest(stream=stream):
                trace = packing.replay([4, 6], stream)
                self.assertEqual((trace[-1].best_count, trace[-1].reserve_count), costs)
                self.assertEqual(trace[1].best_bin, 1)
                self.assertEqual(trace[1].reserve_bin, 2)

def enumerate_optimum(items):
    def search(i, loads):
        if i == len(items):
            return len(loads)
        value = items[i]
        choices = [search(i + 1, loads + (value,))]
        for j, load in enumerate(loads):
            if load + value <= 10:
                choices.append(search(i + 1, loads[:j] + (load + value,) + loads[j + 1:]))
        return min(choices)
    return search(0, ())


class VerificationTests(unittest.TestCase):
    def test_all_small_instances_against_enumeration_and_audit(self):
        self.assertTrue(hasattr(packing, "audit"))
        for length in range(9):
            for stream in itertools.product((4, 6), repeat=length):
                s, l = stream.count(4), stream.count(6)
                self.assertEqual(packing.offline_optimum(s, l), enumerate_optimum(stream))
                for prefix in [[4], [6], [4, 4, 4, 6, 6]]:
                    frames = packing.replay(prefix, stream)
                    packing.audit(prefix, stream, frames)
                    loads = []
                    for f in frames:
                        choices = [(10 - load - f.size, j) for j, load in enumerate(loads)
                                   if load + f.size <= 10]
                        j = min(choices)[1] if choices else len(loads)
                        if j == len(loads):
                            loads.append(0)
                        loads[j] += f.size
                        self.assertEqual(f.best_bin, j + 1)

    def test_prefix_causality(self):
        history = [6, 4, 4]
        head = [4, 4, 6, 4]
        for tail in itertools.product((4, 6), repeat=5):
            self.assertEqual(packing.replay(history, head + list(tail))[:len(head)],
                             packing.replay(history, head))

    def test_detects_tampered_evidence_and_invalid_orders(self):
        self.assertTrue(hasattr(packing, "audit"))
        frames = packing.replay([6], [4])
        with self.assertRaises(ValueError):
            packing.audit([6], [4], [frames[0]._replace(best_remaining=1)])
        for prefix, stream in (([], [4]), ([4], [5]), ([False], [6])):
            with self.assertRaises(ValueError):
                packing.replay(prefix, stream)

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile


CLI = Path(__file__).with_name("berth.py")


class EntryPointTests(unittest.TestCase):
    def command(self, *args):
        return subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)],
                              capture_output=True, text=True)

    def test_custom_replay_and_bad_input(self):
        self.assertTrue(CLI.is_file(), "replay CLI is required")
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "in.json"
            config.write_text(json.dumps({"history": [4, 6], "stream": [4, 4, 6, 6]}))
            run = self.command("replay", "--input", config)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("first differing placement=2", run.stdout)
            config.write_text(json.dumps({"history": [4, 6], "stream": [4, 7]}))
            bad = self.command("replay", "--input", config)
            self.assertEqual(bad.returncode, 2)
            self.assertIn("4 or 6", bad.stderr)

    def test_study_complete_and_replayable(self):
        self.assertTrue(CLI.is_file(), "experiment CLI is required")
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "run"
            run = self.command("study", "--out", dest)
            self.assertEqual(run.returncode, 0, run.stderr)
            with (dest / "raw.csv").open() as src:
                rows = list(csv.DictReader(src))
            self.assertEqual(len(rows), 256)
            for i in range(0, len(rows), 2):
                a,b = rows[i:i+2]
                self.assertEqual((a["seed"], a["p_large"], a["small"], a["large"]),
                                 (b["seed"], b["p_large"], b["small"], b["large"]))
                self.assertEqual(a["reserve_bins"], b["reserve_bins"])
            self.assertTrue((dest / "worst.csv").is_file())
            self.assertIn("H2", (dest / "report.md").read_text())
            self.assertEqual(self.command("study", "--out", dest).returncode, 2)
