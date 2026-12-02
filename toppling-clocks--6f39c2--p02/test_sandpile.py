import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from oracle import exhaustive
from sandpile import classify, neighbors, parse_fixture, recurrent, replay
from study import paired_chain, study, summary

HERE = Path(__file__).resolve().parent


class ReplayChecks(unittest.TestCase):
    def test_exhaustive_independent_oracle(self):
        self.assertEqual(exhaustive()["board_site_cases"], 1024)

    def test_single_cell_sink_multiplicity_and_no_event(self):
        for initial in range(4):
            result = replay(dict(grid=[[initial]], sites=[[0,0]]))["runs"][0]
            self.assertEqual(result["lost"], 4 if initial == 3 else 0)
            self.assertEqual(result["final"], [[(initial+1) % 4]])
            self.assertEqual(result["profile"], [1] if initial == 3 else [])

    def test_frozen_parallel_frontier(self):
        a = replay(dict(grid=[[3,3,3],[3,3,3],[3,3,3]], sites=[[1,1]]))["runs"][0]
        self.assertEqual(a["profile"], [1,4,5])
        self.assertEqual(a["odometer"], [[1,1,1],[1,2,1],[1,1,1]])
        self.assertEqual((a["size"],a["duration"],a["lost"]), (10,3,12))

    def test_saved_demo_roundtrip_and_independent_forks(self):
        obj = json.loads((HERE/"examples/reversal.json").read_text())
        expected = json.loads((HERE/"examples/replay.json").read_text())
        self.assertEqual(replay(obj), expected)
        self.assertEqual(expected["pair_order"], "discordant")
        self.assertEqual([(x["size"],x["duration"]) for x in expected["runs"]], [(14,8),(15,7)])
        obj["sites"].reverse()
        self.assertEqual(replay(obj)["runs"], expected["runs"][::-1])

    def test_bad_fixtures(self):
        for obj in (None, {}, {"grid":[]}, {"grid":[[1],[2]],"sites":[[0,0]]},
                    {"grid":[[False]],"sites":[[0,0]]}, {"grid":[[4]],"sites":[[0,0]]},
                    {"grid":[[3]],"sites":[[0,-1]]}, {"grid":[[3]],"sites":[]},
                    {"grid":[[3]],"sites":[[0,0.0]]}):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                parse_fixture(obj)

    def test_burning_test_matches_exact_recurrent_count(self):
        # det([[4,-1,-1,0],[-1,4,0,-1],[-1,0,4,-1],[0,-1,-1,4]]) = 192
        self.assertEqual(sum(recurrent(list(b),neighbors(2))
                             for b in itertools.product(range(4),repeat=4)), 192)

    def test_cli_stdin_failure_and_success(self):
        def run(data):
            return subprocess.run([sys.executable,str(HERE/"sandpile.py"),"-"],input=data,
                                  text=True,capture_output=True)
        bad = run("[")
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback",bad.stderr)
        success = run('{"grid":[[3]],"sites":[[0,0]]}')
        self.assertEqual(json.loads(success.stdout)["runs"][0]["lost"],4)


class StudyChecks(unittest.TestCase):
    def test_denominators_and_ties(self):
        pairs = [(0,0,0,0), (0,0,1,1), (2,1,0,0), (1,1,1,1), (3,2,3,3),
                 (2,2,3,2), (3,2,9,5), (4,2,3,3)]
        records = [dict(order=classify(dict(size=a,duration=b),dict(size=c,duration=d)))
                   for a,b,c,d in pairs]
        out = summary(records)
        self.assertEqual(set(out["categories"].values()),{1})
        self.assertEqual((out["conditional_rate"],out["unconditional_rate"]),(0.5,0.125))
        self.assertIsNone(summary(records[:1])["conditional_rate"])

    def test_seed_replay_and_recorded_experiment(self):
        import gzip
        with gzip.open(HERE/"evidence/study.json.gz","rt") as source:
            raw = json.load(source)
        again, witness = paired_chain(7,17,96)
        self.assertEqual(again, raw["records"][:96])
        self.assertEqual(replay(raw["witness"])["pair_order"], "discordant")
        self.assertEqual(raw["overall"]["total"], 1152)
        self.assertEqual(raw["overall"]["comparable"], 150)
        self.assertEqual(raw["overall"]["categories"]["discordant"], 4)
        self.assertEqual(len(raw["by_seed"]), 12)
        self.assertTrue(raw["registered_threshold_passed"])

    def test_custom_study_and_invalid_size(self):
        self.assertIsNone(study([3],[7],3)["registered_threshold_passed"])
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)/"summary.json"
            cmd = [sys.executable, str(HERE/"study.py"),"--sizes","2","--out",str(output)]
            p = subprocess.run(cmd, text=True, capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertFalse(output.exists())
            self.assertNotIn("Traceback",p.stderr)


if __name__ == "__main__":
    unittest.main()
