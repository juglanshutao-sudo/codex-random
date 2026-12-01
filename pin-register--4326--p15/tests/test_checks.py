from pathlib import Path
import tempfile
import unittest

from test_sim import EX, run


class ExpectationTests(unittest.TestCase):
    def test_good_bad_and_complete_trace(self):
        args = (EX / "decade.net", EX / "decade.json")
        good = run(*args, "--expect", EX / "decade.expect.csv")
        bad = run(*args, "--expect", EX / "early-reset.expect.csv")
        self.assertEqual((good.returncode, good.stderr), (0,""))
        self.assertEqual((bad.returncode, bad.stdout), (1,good.stdout))
        self.assertIn("tick 14 before (130 ns): q1 expected 0, got 1", bad.stderr)

    def test_sampling_witness_and_earliest_phase(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/"expect.csv"
            p.write_text("tick,phase,signal,expected\n3,after,a,0\n1,after,b,0\n")
            r = run(EX/"ring.net", EX/"ring.json", "--expect", p)
            self.assertEqual(r.returncode, 1)
            self.assertIn("line 3: tick 1 after (5 ns): b expected 0, got 1; sampled before-edge a=1", r.stderr)

    def test_invalid_checks_do_not_publish_wave(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/"expect.csv"
            wave = Path(directory)/"wave.vcd"
            wave.write_text("keep")
            for rows in ["", "0,after,a,0\n", "1,now,a,0\n", "1,after,n,0\n",
                         "1,after,a,2\n", "1,after,a,0\n1,after,a,1\n", '"broken']:
                p.write_text("tick,phase,signal,expected\n" + rows)
                r = run(EX/"ring.net", EX/"ring.json", "--expect", p, "--vcd", wave)
                self.assertEqual((r.returncode,r.stdout,wave.read_text()), (2,"","keep"))
